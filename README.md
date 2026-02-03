# PDF Table Extraction

This utility reads one or more PDF drawings, extracts the RD value and the
quantities for **Excavation** and **Clearing & Grubbing**, and writes the results
to an Excel spreadsheet.

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
python extract_tables.py /path/to/drawing1.pdf /path/to/drawing2.pdf -o output.xlsx
```

The output Excel file includes these columns:

- PDF Path
- RD
- Excavation Area
- Clearing & Grubbing Area
