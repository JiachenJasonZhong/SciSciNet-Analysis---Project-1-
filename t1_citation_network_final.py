"""
T1 (Part 1): Paper Citation Network
UW Computer Science Papers (2017-2021)

Scalability Solution:
1. Keep all 8,009 UW CS papers as primary nodes
2. Filter external papers: only keep those cited ≥3 times by UW papers
3. Apply PageRank and visualize top 500 most important nodes
"""

import pandas as pd
import networkx as nx
import json
from pathlib import Path
from collections import Counter

# Paths
DATA_DIR = Path(__file__).parent / "data" / "dataset1_networks"
OUTPUT_DIR = Path(__file__).parent / "outputs"

print("="*80)
print("📊 T1 Part 1: Paper Citation Network")
print("="*80)

# Load data
print("\n📂 Step 1: Loading data...")
papers = pd.read_csv(DATA_DIR / "papers.csv", dtype={'PaperID': str})
citations = pd.read_csv(DATA_DIR / "paper_references.csv",
                        dtype={'Citing_PaperID': str, 'Cited_PaperID': str})

print(f"  - UW CS Papers (2017-2021): {len(papers):,}")
print(f"  - Total citation edges: {len(citations):,}")

# Build full network
print("\n🔗 Step 2: Building citation network...")
G = nx.DiGraph()

# Add all UW papers with full metadata
for _, row in papers.iterrows():
    G.add_node(
        row['PaperID'],
        type='UW',
        year=int(row['Year']) if pd.notna(row['Year']) else 0,
        citations=int(row['Citation_Count']) if pd.notna(row['Citation_Count']) else 0,
        doc_type=str(row.get('DocType', 'Unknown'))
    )

# Add all citation edges and count external paper references
external_refs = Counter()
for _, row in citations.iterrows():
    citing = row['Citing_PaperID']
    cited = row['Cited_PaperID']

    if cited not in G.nodes:
        external_refs[cited] += 1

    G.add_edge(citing, cited)

print(f"  - Total nodes (before filtering): {G.number_of_nodes():,}")
print(f"  - Total edges: {G.number_of_edges():,}")
print(f"  - Unique external papers referenced: {len(external_refs):,}")

# Apply scalability filter: keep top K most-cited external papers
print("\n🔍 Step 3: Applying scalability filter...")
TOP_EXTERNAL_PAPERS = 1000

# Sort external papers by citation count and take top K
top_external = sorted(external_refs.items(), key=lambda x: x[1], reverse=True)[:TOP_EXTERNAL_PAPERS]
external_to_keep = {pid for pid, count in top_external}
print(f"  - Top {TOP_EXTERNAL_PAPERS} most-cited external papers selected")
if top_external:
    print(f"  - Citation range: {top_external[0][1]} to {top_external[-1][1]} times")

# First, add all external nodes that meet the threshold
for ext_id in external_to_keep:
    G.add_node(
        ext_id,
        type='External',
        year=0,
        citations=0,
        doc_type='External',
        uw_citations=external_refs[ext_id]
    )

# Remove edges pointing to external papers below threshold
edges_to_remove = []
for u, v in G.edges():
    # If v is not in UW papers and not in external_to_keep, remove the edge
    if v not in G.nodes or (G.nodes[v].get('type') != 'UW' and v not in external_to_keep):
        edges_to_remove.append((u, v))

G.remove_edges_from(edges_to_remove)

# Remove isolated nodes
isolated = [n for n in G.nodes() if G.degree(n) == 0]
G.remove_nodes_from(isolated)

print(f"  - Nodes after filtering: {G.number_of_nodes():,}")
print(f"  - Edges after filtering: {G.number_of_edges():,}")

# Calculate PageRank
print("\n📈 Step 4: Calculating PageRank...")
pagerank = nx.pagerank(G, alpha=0.85)

# Get top 500 nodes for visualization + their neighbors to preserve connectivity
TOP_N = 500
top_nodes_list = sorted(pagerank.keys(), key=lambda x: pagerank[x], reverse=True)[:TOP_N]
top_nodes_set = set(top_nodes_list)

# Include immediate neighbors to avoid isolated nodes
nodes_with_neighbors = set(top_nodes_set)
for node in top_nodes_list:
    # Add all nodes that this node points to (citations)
    nodes_with_neighbors.update(G.successors(node))
    # Add all nodes that point to this node (cited by)
    nodes_with_neighbors.update(G.predecessors(node))

print(f"  - Core nodes selected: {len(top_nodes_set):,}")
print(f"  - Including neighbors: {len(nodes_with_neighbors):,} total nodes")

# Create visualization subgraph
G_viz = G.subgraph(nodes_with_neighbors).copy()

print(f"  - Visualization network: {G_viz.number_of_nodes():,} nodes, {G_viz.number_of_edges():,} edges")

uw_count = sum(1 for n in G_viz.nodes() if G_viz.nodes[n]['type'] == 'UW')
ext_count = sum(1 for n in G_viz.nodes() if G_viz.nodes[n]['type'] == 'External')
print(f"  - UW papers: {uw_count}, External papers: {ext_count}")

# Prepare data for D3.js
print("\n🎨 Step 5: Preparing D3.js data...")
nodes_data = []
for node in G_viz.nodes():
    node_data = {
        'id': node,
        'type': G.nodes[node]['type'],
        'year': G.nodes[node]['year'],
        'citations': G.nodes[node]['citations'],
        'pagerank': pagerank[node],
        'doc_type': G.nodes[node]['doc_type'],
        'is_core': node in top_nodes_set  # Mark if this is a top-N node
    }
    if G.nodes[node]['type'] == 'External':
        # Calculate actual in-degree in the visualization graph
        node_data['uw_citations'] = G_viz.in_degree(node)
    nodes_data.append(node_data)

links_data = []
for source, target in G_viz.edges():
    links_data.append({'source': source, 'target': target})

# Create HTML with embedded scalability solution
html_content = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Citation Network - UW CS Papers (2017-2021)</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
            background: #f8f9fa;
        }
        #container {
            display: flex;
            flex-direction: column;
            height: 100vh;
        }
        #header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px 30px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        #header h1 {
            font-size: 28px;
            font-weight: 600;
            margin-bottom: 8px;
        }
        #header p {
            font-size: 14px;
            opacity: 0.95;
        }
        #content {
            flex: 1;
            display: flex;
            overflow: hidden;
        }
        #graph-container {
            flex: 1;
            position: relative;
            background: white;
        }
        #graph {
            width: 100%;
            height: 100%;
        }
        #sidebar {
            width: 350px;
            background: white;
            border-left: 1px solid #e0e0e0;
            overflow-y: auto;
            padding: 20px;
        }
        .section {
            margin-bottom: 25px;
        }
        .section h3 {
            font-size: 16px;
            margin-bottom: 12px;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 8px;
        }
        .legend-item {
            display: flex;
            align-items: center;
            margin: 10px 0;
            font-size: 14px;
        }
        .legend-color {
            width: 24px;
            height: 24px;
            border-radius: 50%;
            margin-right: 12px;
            border: 2px solid #666;
        }
        .legend-color.uw {
            background: #4a90e2;
        }
        .legend-color.external {
            background: white;
            border: 2px solid #ff7f0e;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            font-size: 13px;
        }
        .stat-item {
            background: #f5f5f5;
            padding: 10px;
            border-radius: 6px;
        }
        .stat-label {
            color: #666;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .stat-value {
            color: #333;
            font-size: 20px;
            font-weight: 600;
            margin-top: 4px;
        }
        .scalability-box {
            background: #fff3cd;
            border: 1px solid #ffc107;
            border-radius: 8px;
            padding: 15px;
            font-size: 13px;
            line-height: 1.6;
        }
        .scalability-box h4 {
            color: #856404;
            margin-bottom: 8px;
            font-size: 14px;
        }
        .scalability-box ol {
            margin-left: 18px;
            color: #666;
        }
        .scalability-box li {
            margin: 5px 0;
        }
        .tooltip {
            position: absolute;
            padding: 12px;
            background: rgba(0, 0, 0, 0.9);
            color: white;
            border-radius: 6px;
            pointer-events: none;
            font-size: 12px;
            display: none;
            max-width: 300px;
            z-index: 1000;
            line-height: 1.5;
        }
        .tooltip strong {
            color: #ffc107;
        }
        .node { cursor: pointer; stroke: #fff; stroke-width: 1.5px; }
        .node.uw { fill: #4a90e2; }
        .node.external { fill: white; stroke: #ff7f0e; stroke-width: 2px; }
        .node.neighbor { opacity: 0.6; }
        .link { fill: none; stroke: #999; stroke-opacity: 0.4; stroke-width: 1px; }
        .link-arrow { fill: #999; opacity: 0.4; }
    </style>
</head>
<body>
    <div id="container">
        <div id="header">
            <h1>📊 Paper Citation Network</h1>
            <p>University of Washington • Computer Science • 2017-2021</p>
        </div>
        <div id="content">
            <div id="graph-container">
                <svg id="graph"></svg>
                <div class="tooltip" id="tooltip"></div>
            </div>
            <div id="sidebar">
                <div class="section">
                    <h3>🎯 Network Statistics</h3>
                    <div class="stats-grid">
                        <div class="stat-item">
                            <div class="stat-label">Total Papers</div>
                            <div class="stat-value">""" + f"{G.number_of_nodes():,}" + """</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-label">Citations</div>
                            <div class="stat-value">""" + f"{G.number_of_edges():,}" + """</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-label">Visualized</div>
                            <div class="stat-value">""" + f"{G_viz.number_of_nodes():,}" + """</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-label">Edges Shown</div>
                            <div class="stat-value">""" + f"{G_viz.number_of_edges():,}" + """</div>
                        </div>
                    </div>
                </div>

                <div class="section">
                    <h3>🏷️ Legend</h3>
                    <div class="legend-item">
                        <div class="legend-color uw"></div>
                        <span><strong>UW Papers</strong> (""" + f"{uw_count}" + """)<br><small>Full metadata available</small></span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-color external"></div>
                        <span><strong>External Papers</strong> (""" + f"{ext_count}" + """)<br><small>Cited by UW papers</small></span>
                    </div>
                    <p style="margin-top: 12px; font-size: 12px; color: #666;">
                        <strong>Node size</strong> = PageRank importance<br>
                        <strong>Hover</strong> for details • <strong>Drag</strong> to move
                    </p>
                </div>

                <div class="section">
                    <h3>⚙️ Scalability Solution</h3>
                    <div class="scalability-box">
                        <h4>How we handle 43,000+ nodes:</h4>
                        <ol>
                            <li><strong>Primary nodes:</strong> All 8,009 UW CS papers</li>
                            <li><strong>External filtering:</strong> Keep top 1,000 most-cited external papers</li>
                            <li><strong>PageRank ranking:</strong> Calculate importance scores</li>
                            <li><strong>Core selection:</strong> Select top 500 most important nodes</li>
                            <li><strong>Include neighbors:</strong> Add all connected nodes to preserve connectivity</li>
                        </ol>
                        <p style="margin-top: 10px; font-size: 12px;">
                            This approach reduces rendering complexity while preserving the complete citation context around the most important papers. Neighbor nodes are shown smaller and more transparent.
                        </p>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const data = """ + json.dumps({'nodes': nodes_data, 'links': links_data}) + """;

        const container = document.getElementById('graph-container');
        const width = container.clientWidth;
        const height = container.clientHeight;

        const svg = d3.select("#graph")
            .attr("width", width)
            .attr("height", height);

        const g = svg.append("g");

        // Zoom
        const zoom = d3.zoom()
            .scaleExtent([0.1, 10])
            .on("zoom", (event) => {
                g.attr("transform", event.transform);
            });
        svg.call(zoom);

        // Arrow marker
        svg.append("defs").append("marker")
            .attr("id", "arrow")
            .attr("viewBox", "0 -5 10 10")
            .attr("refX", 20)
            .attr("refY", 0)
            .attr("markerWidth", 6)
            .attr("markerHeight", 6)
            .attr("orient", "auto")
            .append("path")
            .attr("d", "M0,-5L10,0L0,5")
            .attr("class", "link-arrow");

        // Force simulation
        const simulation = d3.forceSimulation(data.nodes)
            .force("link", d3.forceLink(data.links).id(d => d.id).distance(60))
            .force("charge", d3.forceManyBody().strength(-150))
            .force("center", d3.forceCenter(width / 2, height / 2))
            .force("collision", d3.forceCollide().radius(d => Math.max(5, Math.sqrt(d.pagerank * 500000)) + 3));

        // Links
        const link = g.append("g")
            .selectAll("line")
            .data(data.links)
            .join("line")
            .attr("class", "link")
            .attr("marker-end", "url(#arrow)");

        // Nodes
        const node = g.append("g")
            .selectAll("circle")
            .data(data.nodes)
            .join("circle")
            .attr("class", d => {
                let classes = `node ${d.type.toLowerCase()}`;
                if (!d.is_core) classes += ' neighbor';
                return classes;
            })
            .attr("r", d => {
                // Core nodes get full size, neighbors get smaller size
                const baseSize = Math.max(4, Math.sqrt(d.pagerank * 500000));
                return d.is_core ? baseSize : Math.max(3, baseSize * 0.7);
            })
            .call(drag(simulation));

        // Tooltip
        const tooltip = d3.select("#tooltip");

        node.on("mouseover", (event, d) => {
            let html = `<strong>Type:</strong> ${d.type}<br>`;

            if (d.type === 'UW') {
                html += `<strong>Year:</strong> ${d.year}<br>`;
                html += `<strong>Document Type:</strong> ${d.doc_type}<br>`;
                html += `<strong>Citations:</strong> ${d.citations}<br>`;
            } else {
                html += `<strong>Cited by:</strong> ${d.uw_citations} UW papers<br>`;
            }

            html += `<strong>PageRank:</strong> ${d.pagerank.toFixed(6)}<br>`;
            html += `<strong>ID:</strong> ${d.id.substring(0, 16)}...`;

            tooltip
                .style("display", "block")
                .style("left", (event.pageX + 10) + "px")
                .style("top", (event.pageY - 10) + "px")
                .html(html);
        })
        .on("mouseout", () => {
            tooltip.style("display", "none");
        });

        simulation.on("tick", () => {
            link
                .attr("x1", d => d.source.x)
                .attr("y1", d => d.source.y)
                .attr("x2", d => d.target.x)
                .attr("y2", d => d.target.y);

            node
                .attr("cx", d => d.x)
                .attr("cy", d => d.y);
        });

        function drag(simulation) {
            function dragstarted(event) {
                if (!event.active) simulation.alphaTarget(0.3).restart();
                event.subject.fx = event.subject.x;
                event.subject.fy = event.subject.y;
            }
            function dragged(event) {
                event.subject.fx = event.x;
                event.subject.fy = event.y;
            }
            function dragended(event) {
                if (!event.active) simulation.alphaTarget(0);
                event.subject.fx = null;
                event.subject.fy = null;
            }
            return d3.drag()
                .on("start", dragstarted)
                .on("drag", dragged)
                .on("end", dragended);
        }
    </script>
</body>
</html>
"""

output_file = OUTPUT_DIR / "t1_paper_citation_network.html"
with open(output_file, 'w') as f:
    f.write(html_content)

print(f"\n✅ Created citation network visualization")
print(f"   File: {output_file}")
print(f"   Nodes: {len(nodes_data):,} ({uw_count} UW + {ext_count} External)")
print(f"   Links: {len(links_data):,}")
print("\n" + "="*80)