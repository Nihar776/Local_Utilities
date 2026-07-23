import os
import shutil
import itertools
from pathlib import Path

def get_files(folder_path, sort_by='name', reverse=False):
    files = [f for f in Path(folder_path).iterdir() if f.is_file()]
    if sort_by == 'name':
        files.sort(key=lambda x: x.name, reverse=reverse)
    elif sort_by == 'modified':
        files.sort(key=lambda x: x.stat().st_mtime, reverse=reverse)
    elif sort_by == 'size':
        files.sort(key=lambda x: x.stat().st_size, reverse=reverse)
    return files

def generate_complex_names(template, variables, total_needed):
    """
    Generates names based on a template and a dict of variables.
    Example: template="DAA.{year}-{term}", vars={"year": [2024, 2025], "term": ["S", "R"]}
    """
    # Get the list of keys in the order they appear in the template
    keys = []
    temp_str = template
    while '{' in temp_str:
        start = temp_str.find('{')
        end = temp_str.find('}')
        keys.append(temp_str[start+1:end])
        temp_str = temp_str[end+1:]

    # Extract the value lists for these keys
    value_lists = [variables[k] for k in keys]
    
    # Create Cartesian Product (Nested Loops)
    product = itertools.product(*value_lists)
    
    generated_names = []
    for combo in product:
        # Replace {key} with the corresponding value from the current combination
        name = template
        for i, key in enumerate(keys):
            name = name.replace(f"{{{key}}}", str(combo[i]))
        generated_names.append(name)
    
    # Handle cases where we need more names than the pattern produces (loop the pattern)
    # or fewer names than produced (truncate the list)
    while len(generated_names) < total_needed:
        generated_names.extend(generated_names)
        
    return generated_names[:total_needed]

def main():
    print("--- Advanced Combinatorial File Renamer ---")
    
    # 1. Setup Folders
    source_folder = input("Enter source folder path: ").strip()
    target_folder = input("Enter target folder (leave blank for in-place): ").strip()
    
    if not os.path.exists(source_folder):
        print("Invalid source folder."); return

    # 2. Sorting
    print("\nSort files by: [1] Name, [2] Modified, [3] Size")
    sort_map = {'1': 'name', '2': 'modified', '3': 'size'}
    sort_key = sort_map.get(input("Choice: "), 'name')
    is_reverse = True if input("Order: [A]scending, [D]escending: ").lower() == 'd' else False

    files = get_files(source_folder, sort_by=sort_key, reverse=is_reverse)
    num_files = len(files)
    print(f"Found {num_files} files.")

    # 3. Complex Pattern Definition
    print("\n--- Define your Pattern ---")
    print("Example Template: DAA.PYP.{year}-{term}")
    template = input("Enter Template: ")
    
    variables = {}
    # We detect how many {brackets} are in the template and ask for each one
    import re
    placeholders = re.findall(r'\{(.*?)\}', template)
    
    for p in placeholders:
        print(f"\nDefining values for {{{p}}}:")
        print(f"Enter comma-separated values (e.g. 2024, 2025) or a range (e.g. 1-10)")
        val_input = input(f"Values for {p}: ")
        
        if '-' in val_input and ',' not in val_input: # It's a range
            start, end = map(int, val_input.split('-'))
            variables[p] = [str(i) for i in range(start, end + 1)]
        else: # It's a list
            variables[p] = [v.strip() for v in val_input.split(',')]

    new_names = generate_complex_names(template, variables, num_files)

    # 4. Dry Run (Preview) - VERY IMPORTANT
    print("\n--- PREVIEW (First 10 files) ---")
    for i in range(min(10, num_files)):
        print(f"{files[i].name}  --->  {new_names[i]}{files[i].suffix}")
    
    confirm = input("\nProceed with renaming? (y/n): ").lower()
    if confirm != 'y':
        print("Operation cancelled.")
        return

    # 5. Execution
    if target_folder and not os.path.exists(target_folder):
        os.makedirs(target_folder)

    for file, new_name in zip(files, new_names):
        dest_path = Path(target_folder) if target_folder else Path(source_folder)
        final_path = dest_path / (new_name + file.suffix)
        
        if target_folder:
            shutil.copy(file, final_path)
        else:
            file.rename(final_path)
            
    print(f"\nSuccessfully processed {num_files} files!")

if __name__ == "__main__":
    main()