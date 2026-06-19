import os
import subprocess
import shutil

src_root = os.path.abspath('extracted/resources/app')
dest_root = os.path.abspath('src')
pycdc_path = os.path.abspath('pycdc/pycdc.exe')

if not os.path.exists(dest_root):
    os.makedirs(dest_root)

print(f"Starting decompilation from {src_root} to {dest_root}")

count_decompiled = 0
count_copied = 0

for root, dirs, files in os.walk(src_root):
    for file in files:
        src_file_path = os.path.join(root, file)
        rel_path = os.path.relpath(src_file_path, src_root)
        dest_file_path = os.path.join(dest_root, rel_path)
        
        # Determine directory of destination file
        dest_dir = os.path.dirname(dest_file_path)
        if not os.path.exists(dest_dir):
            os.makedirs(dest_dir)
            
        if file.endswith('.pyc'):
            # Decompile it to a .py file
            py_rel_path = rel_path[:-4] + '.py'
            py_dest_file_path = os.path.join(dest_root, py_rel_path)
            
            print(f"Decompiling: {rel_path} -> {py_rel_path}")
            
            try:
                # Run pycdc.exe and capture stdout
                result = subprocess.run([pycdc_path, src_file_path], capture_output=True, text=True, encoding='utf-8', errors='ignore')
                
                # Check output content
                out_content = result.stdout
                
                # Write to the destination .py file
                with open(py_dest_file_path, 'w', encoding='utf-8') as f_out:
                    f_out.write(out_content)
                    
                # If there is stderr, append it as comments
                if result.stderr:
                    with open(py_dest_file_path, 'a', encoding='utf-8') as f_out:
                        f_out.write("\n# Decompilation Warnings/Errors:\n")
                        for line in result.stderr.splitlines():
                            f_out.write(f"# {line}\n")
                count_decompiled += 1
            except Exception as e:
                print(f"Failed to decompile {rel_path}: {e}")
        else:
            # Just copy the file as-is
            print(f"Copying resource: {rel_path}")
            try:
                shutil.copy2(src_file_path, dest_file_path)
                count_copied += 1
            except Exception as e:
                print(f"Failed to copy {rel_path}: {e}")

print(f"Decompilation complete! Decompiled {count_decompiled} files, copied {count_copied} files.")
