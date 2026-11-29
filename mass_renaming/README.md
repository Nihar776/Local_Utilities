# Mass Renaming Utility 🏷️

A Python script designed for bulk file renaming using Cartesian product variable expansion, customizable sorting, and safe collision management.

---

## 🌟 Key Capabilities

- **Cartesian Product Name Expansion**: Specify patterns with multiple variable dimensions (e.g. `{year}`, `{term}`, `{subject}`, `{lecture}`) to generate systematically structured filenames.
- **Smart Pattern Looping & Truncation**: Automatically loops or trims pattern generation to match the exact number of target files.
- **Multi-Criteria File Sorting**: Sorts target folder files by:
  - `name`: Alphabetical order
  - `modified`: Last modification timestamp (ascending or descending)
  - `size`: File size (ascending or descending)
- **Automatic Collision Avoidance**: Preserves original files if filenames collide and prevents unintended overwrites.

---

## 🚀 How It Works

### Cartesian Expansion Example
Suppose you have a directory of lecture slides or student papers and want to apply a standardized schema:

```python
template = "CS101.{year}-{term}_{assignment}"
variables = {
    "year": [2025, 2026],
    "term": ["Spring", "Fall"],
    "assignment": ["HW1", "HW2"]
}
```

This generates:
1. `CS101.2025-Spring_HW1`
2. `CS101.2025-Spring_HW2`
3. `CS101.2025-Fall_HW1`
4. `CS101.2025-Fall_HW2`
5. `CS101.2026-Spring_HW1`
...and maps them sequentially to the sorted files in the folder.

---

## 💻 Running the Script

1. Open `mass_renaming.py` to configure your target folder path, template, and variable dictionary.
2. Run the script:
   ```bash
   python mass_renaming/mass_renaming.py
   ```

---

## 📦 Module Structure

```text
mass_renaming/
├── mass_renaming.py          # Core batch renaming implementation
└── README.md                 # Module documentation
```
