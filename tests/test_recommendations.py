"""Focused recommendation and history tests without Home Assistant."""

import asyncio
import importlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "heat_pump_curve_optimizer"
PACKAGE = "_curve_optimizer_test"
WINDOW_SECONDS = 48 * 3600


def load_modules():
    package = ModuleType(PACKAGE)
    package.__path__ = [str(ROOT)]
    config_flow = ModuleType(f"{PACKAGE}.config_flow")
    config_flow.THERMOSTATS = "thermostats"
    config_flow.OUTDOOR = "outdoor_temp_entity"
    config_flow.ROOM_LEVEL = "room_level_entity"
    config_flow.CALCULATION_INTERVAL = "calculation_interval_hours"
    config_flow.SUPPLY = "supply_temp_entity"
    config_flow.SLOPE = "curve_slope_entity"
    config_flow.ROOM_TEMPERATURE_GUARDRAIL = "room_temperature_guardrail"

    class FakeCoordinator:
        def __class_getitem__(cls, item):
            return cls

        def __init__(self, hass, *args, **kwargs):
            self.hass = hass
            self.config_entry = kwargs["config_entry"]
            self.update_interval = kwargs.get("update_interval")
            self.data = None
            self.refresh_requests = 0
            self.listener_updates = 0

        async def async_request_refresh(self):
            self.refresh_requests += 1

        def async_update_listeners(self):
            self.listener_updates += 1

    class FakeStore:
        def __init__(self, hass, version, key):
            self.data = None

        async def async_load(self):
            return self.data

        async def async_save(self, data):
            self.data = data

        def async_delay_save(self, data_func, delay):
            self.data = data_func()

    config_entries = ModuleType("homeassistant.config_entries")
    config_entries.ConfigEntry = object
    core = ModuleType("homeassistant.core")
    core.HomeAssistant = object
    core.callback = lambda func: func
    event = ModuleType("homeassistant.helpers.event")
    event.async_track_state_change_event = lambda hass, entities, action: lambda: None
    event.async_track_time_interval = lambda hass, action, interval: lambda: None
    storage = ModuleType("homeassistant.helpers.storage")
    storage.Store = FakeStore
    update_coordinator = ModuleType("homeassistant.helpers.update_coordinator")
    update_coordinator.DataUpdateCoordinator = FakeCoordinator
    dt = ModuleType("homeassistant.util.dt")
    dt.utcnow = lambda: datetime.now(timezone.utc)
    components = ModuleType("homeassistant.components")
    components.__path__ = []
    recorder = ModuleType("homeassistant.components.recorder")
    recorder.__path__ = []
    recorder_history = ModuleType("homeassistant.components.recorder.history")
    recorder_history.get_significant_states = lambda *args, **kwargs: {}
    modules = {
        PACKAGE: package,
        f"{PACKAGE}.config_flow": config_flow,
        "homeassistant": ModuleType("homeassistant"),
        "homeassistant.components": components,
        "homeassistant.components.recorder": recorder,
        "homeassistant.components.recorder.history": recorder_history,
        "homeassistant.config_entries": config_entries,
        "homeassistant.core": core,
        "homeassistant.helpers": ModuleType("homeassistant.helpers"),
        "homeassistant.helpers.event": event,
        "homeassistant.helpers.storage": storage,
        "homeassistant.helpers.update_coordinator": update_coordinator,
        "homeassistant.util": ModuleType("homeassistant.util"),
        "homeassistant.util.dt": dt,
    }
    with patch.dict(sys.modules, modules):
        algorithm = importlib.import_module(f"{PACKAGE}.curve_optimizer")
        history = importlib.import_module(f"{PACKAGE}.heating_history")
        coordinator = importlib.import_module(f"{PACKAGE}.coordinator")
    return algorithm, history, coordinator


algorithm, history_module, coordinator = load_modules()
Room = algorithm.Room
recommend = algorithm.recommend
HeatingHistory = history_module.HeatingHistory


def room(entity_id, current, target, fraction, action="idle"):
    return Room(
        entity_id,
        current,
        target,
        action,
        WINDOW_SECONDS * fraction,
        WINDOW_SECONDS,
    )


class RecommendationTests(unittest.TestCase):
    def test_longest_heating_time_selects_priority_room(self):
        result = recommend(40, [
            room("cold-but-low-demand", 19, 20, 0.2),
            room("priority", 20, 20, 0.8),
        ])
        self.assertEqual(result.priority_room, "priority")
        self.assertEqual(result.priority_heating_fraction, 0.8)
        self.assertEqual((result.slope, result.direction), (39, "lower"))

    def test_cold_priority_room_raises_curve(self):
        result = recommend(40, [
            room("priority", 19.4, 20, 0.95, action="heating"),
            room("warm", 23, 20, 0.1),
        ])
        self.assertEqual((result.slope, result.direction), (41, "raise"))

    def test_priority_room_near_target_uses_heating_share(self):
        lower = recommend(40, [room("priority", 20, 20, 0.89)])
        hold = recommend(40, [room("priority", 20, 20, 0.9)])
        self.assertEqual((lower.slope, lower.direction), (39, "lower"))
        self.assertEqual((hold.slope, hold.direction), (40, "hold"))

    def test_warm_priority_room_lowers_even_with_high_heating_share(self):
        result = recommend(40, [room("priority", 20.6, 20, 0.95, action="heating")])
        self.assertEqual((result.slope, result.direction), (39, "lower"))

    def test_other_room_guardrail_blocks_lowering(self):
        rooms = [
            room("priority", 20, 20, 0.5),
            room("other", 17.9, 20, 0.1),
        ]
        result = recommend(40, rooms, room_temperature_guardrail=2)
        self.assertEqual((result.slope, result.direction), (40, "hold"))

    def test_other_room_guardrail_is_configurable(self):
        rooms = [
            room("priority", 20, 20, 0.5),
            room("other", 18.9, 20, 0.1),
        ]
        self.assertEqual(
            recommend(40, rooms, room_temperature_guardrail=2).direction, "lower"
        )
        self.assertEqual(
            recommend(40, rooms, room_temperature_guardrail=1).direction, "hold"
        )

    def test_other_room_guardrail_does_not_block_raise(self):
        rooms = [
            room("priority", 19, 20, 0.95, action="heating"),
            room("other", 17, 20, 0.1),
        ]
        self.assertEqual(
            recommend(40, rooms, room_temperature_guardrail=2).direction, "raise"
        )

    def test_invalid_inputs_rejected(self):
        for slope, rooms, guardrail in [
            (float("nan"), [room("a", 20, 20, 0)], 2),
            (40, [], 2),
            (40, [room("a", 20, 20, 0)], -1),
            (40, [room("a", 20, 20, 1.5)], 2),
        ]:
            with self.subTest(slope=slope, rooms=rooms, guardrail=guardrail):
                with self.assertRaises(ValueError):
                    recommend(slope, rooms, room_temperature_guardrail=guardrail)


class HeatingHistoryTests(unittest.TestCase):
    def test_tracks_heating_intervals_and_rolling_window(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        start = 1_000_000.0
        tracker.initialize("climate.a", "idle", start)
        tracker.record("climate.a", "heating", start + 3600)
        tracker.record("climate.a", "idle", start + 7200)
        tracker.record("climate.a", "heating", start + WINDOW_SECONDS - 3600)
        metrics = tracker.metrics(
            "climate.a", start + WINDOW_SECONDS, require_full_window=False
        )
        self.assertIsNotNone(metrics)
        self.assertAlmostEqual(metrics.heating_seconds, 7200)
        self.assertAlmostEqual(metrics.heating_fraction, 1 / 24)

    def test_restores_active_heating_interval(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        start = 1_000_000.0
        tracker.initialize("climate.a", "heating", start)
        restored = HeatingHistory(WINDOW_SECONDS)
        restored.restore(tracker.as_storage(start + 3600))
        restored.initialize("climate.a", "heating", start + 3600)
        metrics = restored.metrics(
            "climate.a", start + WINDOW_SECONDS, require_full_window=False
        )
        self.assertIsNotNone(metrics)
        self.assertAlmostEqual(metrics.heating_seconds, WINDOW_SECONDS)

    def test_requires_full_observation_window_for_recommendations(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        now = 1_000_000.0
        tracker.initialize("climate.a", "idle", now)
        self.assertIsNone(tracker.metrics("climate.a", now + 3600))

    def test_imports_recorder_observations_with_exact_window_boundaries(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        start = 1_000_000.0
        now = start + WINDOW_SECONDS
        observations = [
            (start - 3600, "idle"),
            (start + 6 * 3600, "heating"),
            (start + 12 * 3600, "idle"),
            (start + 30 * 3600, "heating"),
            (start + 36 * 3600, "idle"),
            (now + 3600, "heating"),
        ]

        self.assertTrue(tracker.import_observations("climate.a", observations, now))
        metrics = tracker.metrics("climate.a", now)
        self.assertIsNotNone(metrics)
        self.assertAlmostEqual(metrics.coverage_seconds, WINDOW_SECONDS)
        self.assertAlmostEqual(metrics.heating_seconds, 12 * 3600)

    def test_import_does_not_replace_better_stored_coverage(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        start = 1_000_000.0
        now = start + WINDOW_SECONDS
        tracker.initialize("climate.a", "idle", start)
        tracker.record("climate.a", "heating", start + 12 * 3600)
        tracker.record("climate.a", "idle", start + 24 * 3600)

        self.assertFalse(
            tracker.import_observations(
                "climate.a",
                [(start + 24 * 3600, "idle"), (now, "idle")],
                now,
            )
        )
        metrics = tracker.metrics("climate.a", now)
        self.assertIsNotNone(metrics)
        self.assertAlmostEqual(metrics.heating_seconds, 12 * 3600)

    def test_import_without_valid_hvac_action_is_not_usable(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        start = 1_000_000.0
        now = start + WINDOW_SECONDS

        self.assertFalse(
            tracker.import_observations(
                "climate.a",
                [(start, None), (now, None)],
                now,
            )
        )
        self.assertIsNone(tracker.metrics("climate.a", now))

    def test_missing_action_gap_keeps_imported_window_incomplete(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        start = 1_000_000.0
        now = start + WINDOW_SECONDS
        observations = [
            (start, "idle"),
            (start + 12 * 3600, "heating"),
            (start + 24 * 3600, None),
            (start + 25 * 3600, "idle"),
            (now, "idle"),
        ]

        self.assertTrue(tracker.import_observations("climate.a", observations, now))
        metrics = tracker.metrics(
            "climate.a", now, require_full_window=False
        )
        self.assertIsNotNone(metrics)
        self.assertAlmostEqual(metrics.coverage_seconds, 23 * 3600)
        self.assertIsNone(tracker.metrics("climate.a", now))

    def test_short_gaps_are_excluded_from_heating_and_coverage(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        start = 1_000_000.0
        tracker.initialize("climate.a", "heating", start)
        tracker.record("climate.a", None, start + 3600)
        tracker.record("climate.a", "heating", start + 3900)
        tracker.record("climate.a", "idle", start + 7200)

        metrics = tracker.metrics("climate.a", start + WINDOW_SECONDS)
        self.assertAlmostEqual(metrics.coverage_seconds, WINDOW_SECONDS - 300)
        self.assertAlmostEqual(metrics.heating_seconds, 6900)
        self.assertAlmostEqual(metrics.heating_fraction, 6900 / (WINDOW_SECONDS - 300))
        self.assertIsNone(tracker.metrics("climate.a", start + WINDOW_SECONDS - 1))

    def test_gap_over_five_minutes_resets_full_window(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        start = 1_000_000.0
        tracker.initialize("climate.a", "idle", start)
        tracker.record("climate.a", None, start + 3600)
        tracker.record("climate.a", "idle", start + 3901)
        metrics = tracker.metrics("climate.a", start + WINDOW_SECONDS, require_full_window=False)
        self.assertEqual(metrics.coverage_seconds, WINDOW_SECONDS - 3901)
        self.assertIsNone(tracker.metrics("climate.a", start + WINDOW_SECONDS))

    def test_recorder_import_and_restart_preserve_short_gaps(self):
        tracker = HeatingHistory(WINDOW_SECONDS)
        start = 1_000_000.0
        end = start + WINDOW_SECONDS
        self.assertTrue(tracker.import_observations("climate.a", [
            (start, "heating"), (start + 3600, None),
            (start + 3660, "idle"), (start + 7200, "heating"),
        ], end))
        saved = tracker.as_storage(end)
        restored = HeatingHistory(WINDOW_SECONDS)
        restored.restore(saved)
        restored.initialize("climate.a", "heating", end)
        metrics = restored.metrics("climate.a", end)
        self.assertAlmostEqual(metrics.coverage_seconds, WINDOW_SECONDS - 60)
        self.assertAlmostEqual(metrics.heating_seconds, 3600 + WINDOW_SECONDS - 7200)

        tracker.record("climate.a", None, end)
        restored.restore(tracker.as_storage(end + 10))
        restored.initialize("climate.a", "idle", end + 60)
        metrics = restored.metrics("climate.a", end + 60)
        self.assertAlmostEqual(metrics.coverage_seconds, WINDOW_SECONDS - 120)


def state(value, **attributes):
    return SimpleNamespace(state=value, attributes=attributes)

def recorded_state(updated, **attributes):
    return SimpleNamespace(
        last_updated=updated, state="heat", attributes=attributes
    )


class CoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.settings = {
            "thermostats": ["climate.a", "climate.b"],
            "outdoor_temp_entity": "sensor.outdoor",
            "room_level_entity": "sensor.room_level",
            "supply_temp_entity": "sensor.supply",
            "curve_slope_entity": "sensor.slope",
            "calculation_interval_hours": 48,
            "room_temperature_guardrail": 2.0,
        }
        self.states = {
            "climate.a": state(
                "heat", current_temperature=20, temperature=20,
                temperature_unit="°C", hvac_action="idle"
            ),
            "climate.b": state(
                "heat", current_temperature=21, temperature=21,
                temperature_unit="°C", hvac_action="idle"
            ),
            "sensor.outdoor": state("3", unit_of_measurement="°C"),
            "sensor.supply": state("32", unit_of_measurement="°C"),
            "sensor.slope": state("40"),
            "sensor.room_level": state("20", unit_of_measurement="°C"),
        }
        self.hass = SimpleNamespace(states=SimpleNamespace(get=self.states.get), services=Mock())
        self.hass.config = SimpleNamespace(components={"recorder"})

        async def run_in_executor(target, *args):
            return target(*args)

        self.hass.async_add_executor_job = run_in_executor
        self.hass.async_create_task = asyncio.create_task

    def update(self, data=None, options=None, history_start_offset=WINDOW_SECONDS):
        entry = SimpleNamespace(
            data=data if data is not None else self.settings,
            options=options or {},
            entry_id="test",
        )
        instance = coordinator.CurveCoordinator(self.hass, entry)
        now = coordinator.dt_util.utcnow().timestamp()
        start = now - history_start_offset
        for entity_id in self.settings["thermostats"]:
            action = instance._action(self.states.get(entity_id))
            instance.heating_history.initialize(entity_id, action, start)
        result = asyncio.run(instance._async_update_data())
        self.assertEqual(self.hass.services.mock_calls, [])
        return result

    def test_initialization_bootstraps_from_recorder_history(self):
        now = datetime(2026, 1, 3, tzinfo=timezone.utc)
        start = now - timedelta(seconds=WINDOW_SECONDS)
        recorded = {
            "climate.a": [
                recorded_state(start, hvac_action="idle"),
                recorded_state(start + timedelta(hours=6), hvac_action="heating"),
                recorded_state(start + timedelta(hours=12), hvac_action="idle"),
                recorded_state(start + timedelta(hours=30), hvac_action="heating"),
                recorded_state(start + timedelta(hours=36), hvac_action="idle"),
            ],
            "climate.b": [
                recorded_state(start),
                recorded_state(start + timedelta(hours=24)),
            ],
        }
        entry = SimpleNamespace(data=self.settings, options={}, entry_id="test")
        instance = coordinator.CurveCoordinator(self.hass, entry)

        with (
            patch.object(coordinator.dt_util, "utcnow", return_value=now),
            patch.object(
                coordinator, "get_significant_states", return_value=recorded
            ) as get_history,
        ):
            asyncio.run(instance.async_initialize())
            get_history.assert_called_once()

        metrics = instance.heating_history.metrics(
            "climate.a", now.timestamp(), window_seconds=WINDOW_SECONDS
        )
        self.assertIsNotNone(metrics)
        self.assertAlmostEqual(metrics.coverage_seconds, WINDOW_SECONDS)
        self.assertAlmostEqual(metrics.heating_seconds, 12 * 3600)
        self.assertIsNone(
            instance.heating_history.metrics("climate.b", now.timestamp())
        )

    def test_startup_unavailable_does_not_discard_imported_history(self):
        now = datetime(2026, 1, 3, tzinfo=timezone.utc)
        start = now - timedelta(seconds=WINDOW_SECONDS)
        recorded = {
            "climate.a": [
                recorded_state(start, hvac_action="idle"),
                recorded_state(start + timedelta(hours=12), hvac_action="heating"),
                recorded_state(start + timedelta(hours=24), hvac_action="idle"),
                recorded_state(start + timedelta(hours=36), hvac_action="idle"),
            ],
        }
        self.states["climate.a"] = state("unavailable")
        entry = SimpleNamespace(data=self.settings, options={}, entry_id="test")
        instance = coordinator.CurveCoordinator(self.hass, entry)

        async def initialize_and_update():
            with (
                patch.object(coordinator.dt_util, "utcnow", return_value=now),
                patch.object(coordinator, "get_significant_states", return_value=recorded),
            ):
                await instance.async_initialize()
                await instance._async_update_data()

        asyncio.run(initialize_and_update())

        metrics = instance.heating_history.metrics(
            "climate.a", now.timestamp(), window_seconds=WINDOW_SECONDS
        )
        self.assertIsNotNone(metrics)
        self.assertAlmostEqual(metrics.coverage_seconds, WINDOW_SECONDS)
        self.assertAlmostEqual(metrics.heating_seconds, 12 * 3600)

    def test_startup_recovers_window_after_short_recorder_gap(self):
        now = datetime(2026, 1, 3, tzinfo=timezone.utc)
        start = now - timedelta(seconds=WINDOW_SECONDS)
        recorded = {"climate.a": [
            recorded_state(start, hvac_action="idle"),
            recorded_state(now - timedelta(minutes=10), hvac_action="heating"),
            recorded_state(now - timedelta(minutes=5)),
            recorded_state(now - timedelta(minutes=4, seconds=55), hvac_action="idle"),
        ]}
        entry = SimpleNamespace(data=self.settings, options={}, entry_id="test")
        instance = coordinator.CurveCoordinator(self.hass, entry)

        async def initialize_and_update():
            with (
                patch.object(coordinator.dt_util, "utcnow", return_value=now),
                patch.object(coordinator, "get_significant_states", return_value=recorded),
            ):
                await instance.async_initialize()
                return await instance._async_update_data()

        result = asyncio.run(initialize_and_update())
        self.assertEqual([room.entity_id for room in result.rooms], ["climate.a"])
        self.assertIsNotNone(result.recommendation)
        self.assertAlmostEqual(result.rooms[0].heating_seconds, 300)
        self.assertAlmostEqual(result.rooms[0].coverage_seconds, WINDOW_SECONDS - 5)

    def test_incomplete_recommendation_refreshes_when_an_input_changes(self):
        entry = SimpleNamespace(data=self.settings, options={}, entry_id="test")
        instance = coordinator.CurveCoordinator(self.hass, entry)

        async def initialize_and_change_input():
            await instance.async_initialize()
            instance.data = SimpleNamespace(recommendation=None)
            instance._handle_state_change(
                SimpleNamespace(
                    data={
                        "entity_id": "sensor.outdoor",
                        "new_state": state("-1", unit_of_measurement="°C"),
                    }
                )
            )
            await asyncio.sleep(0)
            instance.data = SimpleNamespace(recommendation=object())
            instance._handle_state_change(
                SimpleNamespace(
                    data={
                        "entity_id": "sensor.outdoor",
                        "new_state": state("-1", unit_of_measurement="°C"),
                    }
                )
            )
            await asyncio.sleep(0)

        asyncio.run(initialize_and_change_input())
        self.assertEqual(instance.refresh_requests, 1)

    def test_complete_data_and_read_only_recommendation(self):
        result = self.update()
        self.assertEqual((result.recommendation.slope, result.recommendation.mode), (
            39, "heating_duty_cycle"
        ))
        self.assertEqual(result.issues, [])
        self.assertEqual(result.room_level, 20)
        self.assertEqual(result.calculation_interval_hours, 48)
        self.assertEqual(result.room_temperature_guardrail, 2)

    def test_configured_calculation_interval(self):
        entry = SimpleNamespace(data=self.settings, options={}, entry_id="test")
        instance = coordinator.CurveCoordinator(self.hass, entry)
        self.assertEqual(instance.update_interval, timedelta(hours=48))

    def test_hourly_display_updates_without_recalculating_recommendation(self):
        now = datetime(2026, 1, 3, tzinfo=timezone.utc)
        entry = SimpleNamespace(data=self.settings, options={}, entry_id="test")
        instance = coordinator.CurveCoordinator(self.hass, entry)
        for entity_id in self.settings["thermostats"]:
            instance.heating_history.initialize(
                entity_id, "idle", now.timestamp() - WINDOW_SECONDS
            )
        instance.heating_history.record("climate.a", "heating", now.timestamp() - 3600)
        self.states["climate.a"] = state(
            "heat", current_temperature=20, temperature=20,
            temperature_unit="°C", hvac_action="heating"
        )
        with patch.object(coordinator.dt_util, "utcnow", return_value=now):
            instance.data = asyncio.run(instance._async_update_data())
        original_recommendation = instance.data.recommendation
        self.assertAlmostEqual(instance.data.rooms[0].heating_fraction, 1 / 48)
        self.states["climate.a"] = state(
            "heat", current_temperature=18, temperature=20,
            temperature_unit="°C", hvac_action="heating"
        )
        with patch.object(coordinator, "recommend", wraps=coordinator.recommend) as recommend:
            instance._update_heating_display(now + timedelta(hours=1))
            recommend.assert_not_called()
        self.assertAlmostEqual(instance.data.rooms[0].heating_fraction, 2 / 48)
        self.assertEqual(instance.data.recommendation, original_recommendation)
        self.assertEqual(instance.update_interval, timedelta(hours=48))
        self.assertEqual(instance.listener_updates, 1)

    def test_hourly_display_excludes_thermostats_without_valid_data(self):
        now = datetime(2026, 1, 3, tzinfo=timezone.utc)
        entry = SimpleNamespace(data=self.settings, options={}, entry_id="test")
        instance = coordinator.CurveCoordinator(self.hass, entry)
        for entity_id in self.settings["thermostats"]:
            instance.heating_history.initialize(
                entity_id, "idle", now.timestamp() - WINDOW_SECONDS
            )
        with patch.object(coordinator.dt_util, "utcnow", return_value=now):
            instance.data = asyncio.run(instance._async_update_data())
        original_recommendation = instance.data.recommendation
        self.states["climate.a"] = state("unavailable")
        instance._update_heating_display(now + timedelta(hours=1))
        self.assertEqual([room.entity_id for room in instance.data.rooms], ["climate.b"])
        self.assertEqual(instance.data.recommendation, original_recommendation)

    def test_hourly_display_timer_is_unsubscribed_on_unload(self):
        entry = SimpleNamespace(data=self.settings, options={}, entry_id="test")
        instance = coordinator.CurveCoordinator(self.hass, entry)
        stop_hourly, stop_states = Mock(), Mock()
        with (
            patch.object(coordinator, "async_track_time_interval", return_value=stop_hourly) as track_hourly,
            patch.object(coordinator, "async_track_state_change_event", return_value=stop_states),
        ):
            unsubscribe = asyncio.run(instance.async_initialize())
        track_hourly.assert_called_once_with(
            self.hass, instance._update_heating_display, timedelta(hours=1)
        )
        unsubscribe()
        stop_hourly.assert_called_once()
        stop_states.assert_called_once()

    def test_configured_interval_controls_history_and_recommendation(self):
        for hours in (24, 48, 72):
            with self.subTest(hours=hours):
                settings = {**self.settings, "calculation_interval_hours": hours}
                entry = SimpleNamespace(data=settings, options={}, entry_id="test")
                instance = coordinator.CurveCoordinator(self.hass, entry)
                now = coordinator.dt_util.utcnow().timestamp()
                for entity_id in self.settings["thermostats"]:
                    instance.heating_history.initialize(entity_id, "idle", now - 72 * 3600)
                    instance.heating_history.record(entity_id, "heating", now - 12 * 3600)
                result = asyncio.run(instance._async_update_data())
                self.assertIsNotNone(result.recommendation)
                self.assertAlmostEqual(result.rooms[0].heating_fraction, 12 / hours, places=4)
                self.assertAlmostEqual(result.heating_history_coverage_hours["climate.a"], hours)

    def test_short_gap_keeps_room_eligible_with_measured_coverage(self):
        now = datetime(2026, 1, 3, tzinfo=timezone.utc)
        entry = SimpleNamespace(data=self.settings, options={}, entry_id="test")
        instance = coordinator.CurveCoordinator(self.hass, entry)
        start = now.timestamp() - WINDOW_SECONDS
        for entity_id in self.settings["thermostats"]:
            instance.heating_history.initialize(entity_id, "idle", start)
        instance.heating_history.record("climate.a", None, start + 3600)
        instance.heating_history.record("climate.a", "idle", start + 3660)
        with patch.object(coordinator.dt_util, "utcnow", return_value=now):
            result = asyncio.run(instance._async_update_data())
        self.assertEqual({room.entity_id for room in result.rooms}, {"climate.a", "climate.b"})
        self.assertAlmostEqual(result.heating_history_coverage_hours["climate.a"], 48 - 1 / 60)
        self.assertIsNotNone(result.recommendation)

    def test_longer_interval_does_not_assume_pruned_legacy_history_exists(self):
        tracker = HeatingHistory(72 * 3600)
        now = 1_000_000.0
        tracker.restore({
            "saved_at": now,
            "entities": {"climate.a": {
                "observed_since": now - 72 * 3600,
                "action": "idle", "action_since": None, "intervals": [],
            }},
        })
        self.assertIsNone(tracker.metrics("climate.a", now))
        metrics = tracker.metrics("climate.a", now, require_full_window=False)
        self.assertEqual(metrics.coverage_seconds, 48 * 3600)

    def test_invalid_calculation_interval_is_rejected(self):
        entry = SimpleNamespace(
            data={**self.settings, "calculation_interval_hours": 36},
            options={},
            entry_id="test",
        )
        with self.assertRaises(ValueError):
            coordinator.CurveCoordinator(self.hass, entry)

    def test_invalid_guardrail_blocks_recommendation(self):
        result = self.update(
            options={"room_temperature_guardrail": float("nan")}
        )
        self.assertIsNone(result.recommendation)
        self.assertIsNone(result.room_temperature_guardrail)
        self.assertIn("room_temperature_guardrail_invalid", result.issues)

    def test_room_without_action_is_excluded_not_a_global_failure(self):
        self.states["climate.b"] = state(
            "heat", current_temperature=21, temperature=21, temperature_unit="°C"
        )
        result = self.update()
        self.assertIsNotNone(result.recommendation)
        self.assertEqual(len(result.rooms), 1)
        self.assertIn("thermostat_action_unavailable:climate.b", result.issues)

    def test_incomplete_heating_history_excludes_only_that_room(self):
        result = self.update(history_start_offset=3600)
        self.assertIsNone(result.recommendation)
        self.assertIn("thermostat_heating_history_incomplete:climate.a", result.issues)

    def test_missing_thermostats_or_required_sensors(self):
        result = self.update(data={**self.settings, "thermostats": []})
        self.assertIsNone(result.recommendation)
        self.assertIn("thermostats_not_configured", result.issues)
        for entity in ("sensor.outdoor", "sensor.supply", "sensor.slope", "sensor.room_level"):
            with self.subTest(entity=entity):
                old = self.states.pop(entity)
                self.assertIsNone(self.update().recommendation)
                self.states[entity] = old

    def test_wrong_sensor_units_block_recommendation(self):
        for entity, bad_state in [
            ("sensor.supply", state("32")),
            ("sensor.outdoor", state("37", unit_of_measurement="°F")),
            ("sensor.room_level", state("68", unit_of_measurement="°F")),
        ]:
            with self.subTest(entity=entity):
                old = self.states[entity]
                self.states[entity] = bad_state
                self.assertIsNone(self.update().recommendation)
                self.states[entity] = old

    def test_options_override_entry_data(self):
        old = {"heat_pump_entity": "climate.old", "auto_control": True}
        result = self.update(data=old, options=self.settings)
        self.assertEqual(result.recommendation.slope, 39)


if __name__ == "__main__":
    unittest.main()
