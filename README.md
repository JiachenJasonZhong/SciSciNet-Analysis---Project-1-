# Project 1: Citation Network Visualization

## Overview
Interactive citation network visualization for UW Computer Science papers (2017-2021).

## Features
- Ego-centered citation network (8,009 UW papers + external citations)
- Interactive D3.js force-directed layout
- Scalability solution: 43K+ nodes → 1K visualization
- Node types: UW papers (blue) vs External papers (white)
- Node size = PageRank importance
- Drag, zoom, hover for metadata

## Project Structure
```
project 1/
├── t1_citation_network_final.py    # Main visualization script
├── scripts/
│   └── extract_dataset1.py         # Data extraction from SciSciNet
├── data/
│   └── dataset1_networks/          # Processed data (2017-2021, CS)
│       ├── papers.csv
│       ├── paper_references.csv
│       ├── paper_fields.csv
│       └── paper_author_affiliations.csv
├── outputs/
│   └── t1_paper_citation_network.html  # Interactive visualization
├── requirements.txt
└── README.md
```

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Data Extraction (Optional)
If you need to regenerate the dataset from SciSciNet raw data:
```bash
python scripts/extract_dataset1.py
```
**Note**: This requires the SciSciNet dataset (~82GB) in `/fulldata/`

### 3. Generate Visualization
```bash
python t1_citation_network_final.py
```

### 4. View Results
```bash
open outputs/t1_paper_citation_network.html
```

## Scalability Strategy
1. Keep all 8,009 UW papers
2. Filter external: top 1,000 most-cited
3. PageRank ranking
4. Select top 500 core nodes
5. Include neighbors for connectivity

**Result**: 1,056 nodes, 1,177 edges
