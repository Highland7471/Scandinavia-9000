import openpyxl
import json

excel_path = r'C:\temp\heat_pump.xlsx'
workbook = openpyxl.load_workbook(excel_path, data_only=True)
worksheet = workbook.active

# Extract ALL data
all_parameters = []
for row_num in range(11, worksheet.max_row + 1):
    var_name = worksheet.cell(row_num, 1).value
    data_type = worksheet.cell(row_num, 2).value
    unit = worksheet.cell(row_num, 3).value
    scale = worksheet.cell(row_num, 4).value
    min_val = worksheet.cell(row_num, 5).value
    max_val = worksheet.cell(row_num, 6).value
    step = worksheet.cell(row_num, 7).value
    modbus_addr = worksheet.cell(row_num, 8).value
    description = worksheet.cell(row_num, 13).value
    
    # Skip empty rows
    if not var_name or not data_type:
        continue
    var_name_str = str(var_name).strip()
    if var_name_str.startswith('//') or var_name_str == '':
        continue
    
    all_parameters.append({
        'variable': var_name_str,
        'data_type': str(data_type).strip(),
        'unit': str(unit).strip() if unit else '',
        'scale': scale,
        'min': min_val,
        'max': max_val,
        'step': step,
        'modbus_address': modbus_addr,
        'description': str(description).strip() if description else ''
    })

# Categorize parameters
temperatures = [p for p in all_parameters if 'TMP' in p['variable'].upper() or '°C' in p['unit']]
status_flags = [p for p in all_parameters if p['data_type'] in ['BYTE', 'UBYTE']]
writable = [p for p in all_parameters if p['data_type'] in ['SWORD', 'BYTE', 'WORD']]

print("=== VÄRMEPUMP MODBUS PARAMETRAR - SAMMANFATTNING ===\n")
print(f"Total parametrar: {len(all_parameters)}")
print(f"Temperaturer: {len(temperatures)}")
print(f"Status/Flags (BYTE/UBYTE): {len(status_flags)}")
print(f"Möjligt skrivbara: {len(writable)}\n")

print("=== STATUS & FLAGS PARAMETRAR (BYTE/UBYTE) ===\n")
for i, p in enumerate(status_flags[:30]):
    print(f"{i+1}. {p['variable']}")
    print(f"   Address: {p['modbus_address']}, Type: {p['data_type']}, Range: {p['min']}-{p['max']}\n")

print(f"\n... och {len(status_flags) - 30} fler status parametrar\n")

# Save comprehensive list
with open(r'C:\temp\all_heat_pump_params.json', 'w', encoding='utf-8') as f:
    json.dump({
        'total': len(all_parameters),
        'temperatures': len(temperatures),
        'status_flags': len(status_flags),
        'parameters': all_parameters
    }, f, indent=2, ensure_ascii=False)

print(f"Sparad till: all_heat_pump_params.json")
