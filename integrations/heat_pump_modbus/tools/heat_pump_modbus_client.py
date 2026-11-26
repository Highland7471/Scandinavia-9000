#!/usr/bin/env python3
"""
Värmepump Parafil 2.21.02 KVP - Modbus TCP Client
Läser och skriver parametrar från värmepumpen via Modbus

Användning:
    python heat_pump_modbus_client.py <IP-adress> [<register>]
    
Exempel:
    python heat_pump_modbus_client.py 192.168.1.100
    python heat_pump_modbus_client.py 192.168.1.100 10
"""

import sys
import json
from pathlib import Path

try:
    from pymodbus.client import ModbusTcpClient
    from pymodbus.exceptions import ModbusException
except ImportError:
    print("Error: pymodbus är inte installerat.")
    print("Installera med: pip install pymodbus")
    sys.exit(1)

# Ladda parameterdefinitioner
params_file = Path(__file__).parent.parent / "data" / "heat_pump_params.json"
if not params_file.exists():
    print(f"Error: Kunde inte hitta {params_file}")
    sys.exit(1)

with open(params_file, 'r', encoding='utf-8') as f:
    parameters = json.load(f)

class HeatPumpClient:
    def __init__(self, host, port=502, timeout=5):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.client = None
        
    def connect(self):
        """Anslut till värmepumpen via Modbus TCP"""
        try:
            self.client = ModbusTcpClient(
                host=self.host,
                port=self.port,
                timeout=self.timeout
            )
            if self.client.connect():
                print(f"✓ Ansluten till värmepumpen på {self.host}:{self.port}")
                return True
            else:
                print(f"✗ Kunde inte ansluta till {self.host}:{self.port}")
                return False
        except Exception as e:
            print(f"✗ Anslutningsfel: {e}")
            return False
    
    def disconnect(self):
        """Koppla från"""
        if self.client:
            self.client.close()
            print("Frånkopplad")
    
    def read_register(self, address, count=1, reg_type='input'):
        """Läs ett eller flera register"""
        try:
            if reg_type == 'input':
                result = self.client.read_input_registers(address, count)
            else:
                result = self.client.read_holding_registers(address, count)
            
            if result.isError():
                print(f"✗ Error vid läsning av register {address}: {result}")
                return None
            
            return result.registers
        except Exception as e:
            print(f"✗ Undantag vid läsning: {e}")
            return None
    
    def write_register(self, address, value):
        """Skriv ett value till holding register"""
        try:
            result = self.client.write_register(address, int(value))
            if result.isError():
                print(f"✗ Error vid skrivning av register {address}: {result}")
                return False
            else:
                print(f"✓ Skrev värde {value} till register {address}")
                return True
        except Exception as e:
            print(f"✗ Undantag vid skrivning: {e}")
            return False
    
    def read_all_temperatures(self):
        """Läs alla temperaturgivare"""
        print("\n" + "="*70)
        print("VÄRMEPUMP TEMPERATURER")
        print("="*70 + "\n")
        
        temp_params = [p for p in parameters if 'TMP' in p['variable'].upper()]
        
        for param in sorted(temp_params, key=lambda x: x['modbus_address'] or 999):
            addr = param['modbus_address']
            if addr is None:
                continue
            
            values = self.read_register(addr, 1, 'input')
            if values:
                # Applicera scale faktor
                scale = param.get('scale', 1)
                raw_value = values[0]
                # Behandla som signed int
                if raw_value > 32767:
                    raw_value = raw_value - 65536
                scaled_value = raw_value / scale if scale else raw_value
                
                var_name = param['variable'].split('[')[1].split(']')[0] if '[' in param['variable'] else param['variable']
                print(f"{var_name:30} │ Register {addr:3} │ Raw: {raw_value:6} │ Scaled: {scaled_value:8.1f} °C")
    
    def read_status_flags(self):
        """Läs status-flaggor"""
        print("\n" + "="*70)
        print("VÄRMEPUMP STATUSFLAGGOR")
        print("="*70 + "\n")
        
        status_params = [p for p in parameters if p['data_type'] in ['BYTE', 'UBYTE', 'WORD']]
        
        for param in sorted(status_params, key=lambda x: x['modbus_address'] or 999)[:20]:
            addr = param['modbus_address']
            if addr is None or addr > 50:  # Fokusera på låga register
                continue
            
            values = self.read_register(addr, 1, 'input')
            if values:
                print(f"{param['variable']:40} │ Register {addr:3} │ Värde: {values[0]}")

def print_parameter_info(search_term=None):
    """Skriv ut info om parametrar"""
    print("\n" + "="*80)
    print("VÄRMEPUMP PARAMETRAR - MODBUS REGISTER MAPPING")
    print("="*80 + "\n")
    
    if search_term:
        filtered = [p for p in parameters if search_term.lower() in p['variable'].lower()]
        print(f"Sökresultat för '{search_term}': {len(filtered)} träffar\n")
    else:
        filtered = parameters[:30]
        print(f"Visar första 30 av {len(parameters)} parametrar:\n")
    
    for param in filtered[:30]:
        print(f"Register {param['modbus_address']:4} │ {param['variable']:40} │ Type: {param['data_type']:6}")
        print(f"           │ Enhet: {param['unit']:10} │ Min: {param['min']:6} │ Max: {param['max']:6}")
        if param['description']:
            print(f"           │ Beskrivning: {param['description'][:60]}")
        print()

def main():
    if len(sys.argv) < 2:
        print("Värmepump Modbus TCP Client")
        print("Användning: python heat_pump_modbus_client.py <IP-adress> [operation]\n")
        print("Operationer:")
        print("  read-all       - Läs alla temperaturer")
        print("  read-status    - Läs status-flaggor")
        print("  read <reg>     - Läs specifikt register")
        print("  write <reg> <val> - Skriv värde till register")
        print("  list           - Lista alla parametrar")
        print("  search <term>  - Sök efter parameter\n")
        print("Exempel:")
        print("  python heat_pump_modbus_client.py 192.168.1.100 read-all")
        print("  python heat_pump_modbus_client.py 192.168.1.100 read 10")
        print("  python heat_pump_modbus_client.py 192.168.1.100 search BRINE")
        sys.exit(1)
    
    host = sys.argv[1]
    operation = sys.argv[2] if len(sys.argv) > 2 else "read-all"
    
    # Handla list/search innan anslutning
    if operation == "list":
        print_parameter_info()
        return
    elif operation == "search" and len(sys.argv) > 3:
        print_parameter_info(sys.argv[3])
        return
    
    # Anslut och kör operationen
    client = HeatPumpClient(host)
    if not client.connect():
        sys.exit(1)
    
    try:
        if operation == "read-all":
            client.read_all_temperatures()
        elif operation == "read-status":
            client.read_status_flags()
        elif operation == "read":
            if len(sys.argv) < 4:
                print("Användning: read <register_address>")
                sys.exit(1)
            addr = int(sys.argv[3])
            values = client.read_register(addr, 1, 'input')
            if values:
                print(f"Register {addr}: {values[0]}")
        elif operation == "write":
            if len(sys.argv) < 5:
                print("Användning: write <register_address> <value>")
                sys.exit(1)
            addr = int(sys.argv[3])
            value = int(sys.argv[4])
            client.write_register(addr, value)
        else:
            print(f"Okänd operation: {operation}")
    finally:
        client.disconnect()

if __name__ == "__main__":
    main()
