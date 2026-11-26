import openpyxl
import json

excel_path = r'C:\temp\heat_pump.xlsx'

try:
    workbook = openpyxl.load_workbook(excel_path, data_only=True)
except FileNotFoundError:
    print("File not found, trying alternate path")
    import shutil
    import os
    source = r'C:\Users\chris\OneDrive\Dokument\Värmepump\Kopia av Parafil 2.21.02 KVP (002).xlsx'
    shutil.copy(source, excel_path)
    workbook = openpyxl.load_workbook(excel_path, data_only=True)

worksheet = workbook.active

# Extract data starting from row 11
parameters = []
for row_num in range(11, min(worksheet.max_row + 1, 300)):
    var_name = worksheet.cell(row_num, 1).value
    data_type = worksheet.cell(row_num, 2).value
    unit = worksheet.cell(row_num, 3).value
    scale = worksheet.cell(row_num, 4).value
    min_val = worksheet.cell(row_num, 5).value
    max_val = worksheet.cell(row_num, 6).value
    step = worksheet.cell(row_num, 7).value
    modbus_addr = worksheet.cell(row_num, 8).value
    description = worksheet.cell(row_num, 13).value
    
    # Skip empty rows or header comments
    if not var_name:
        continue
    var_name_str = str(var_name).strip()
    if var_name_str.startswith('//') or var_name_str == '':
        continue
    
    # Only include rows with actual data type
    if data_type:
        parameters.append({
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

print(f'Total parameters found: {len(parameters)}\n')
print('=== FIRST 30 PARAMETERS ===\n')
for i, param in enumerate(parameters[:30]):
    print(f"{i+1}. {param['variable']}")
    print(f"   Type: {param['data_type']}, Unit: {param['unit']}, Modbus: {param['modbus_address']}")
    if param['description']:
        print(f"   Desc: {param['description'][:60]}")
    print()

# Save to JSON for later use
with open(r'C:\temp\heat_pump_params.json', 'w', encoding='utf-8') as f:
    json.dump(parameters, f, indent=2, ensure_ascii=False)
print(f"Saved all {len(parameters)} parameters to heat_pump_params.json")
