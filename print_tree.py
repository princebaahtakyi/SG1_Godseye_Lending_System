import os

IGNORE_FOLDERS = {"venv", "__pycache__", ".git", ".DS_Store", "env", "env3", "node_modules"}

def print_tree(path, indent=""):
    try:
        items = sorted(os.listdir(path))
    except PermissionError:
        return

    for i, item in enumerate(items):
        if item in IGNORE_FOLDERS:
            continue

        full_path = os.path.join(path, item)
        connector = "└── " if i == len(items) - 1 else "├── "
        print(indent + connector + item)

        if os.path.isdir(full_path):
            extension = "    " if i == len(items) - 1 else "│   "
            print_tree(full_path, indent + extension)


if __name__ == "__main__":
    print("\n📂 Simplified Project Folder Tree\n")
    print_tree(".")
    print("\n")
