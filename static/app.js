document.addEventListener("DOMContentLoaded", () => {
  const graphRoot = document.getElementById("graph-root");
  const graphDataScript = document.getElementById("graph-data");

  if (!graphRoot || !graphDataScript) {
    return;
  }

  let graph;
  try {
    graph = JSON.parse(graphDataScript.textContent);
  } catch (error) {
    graphRoot.innerHTML = "<p style='padding:16px;color:#fff;'>Graph data could not be loaded.</p>";
    return;
  }

  const nodes = graph.nodes || [];
  const edges = graph.edges || [];

  const width = graphRoot.clientWidth || 900;
  const height = 420;
  const centerX = width / 2;
  const centerY = height / 2;
  const radius = Math.min(width, height) * 0.32;

  const positionedNodes = nodes.map((node, index) => {
    if (index === 0) {
      return { ...node, x: centerX, y: centerY };
    }

    const angle = ((index - 1) / Math.max(nodes.length - 1, 1)) * Math.PI * 2;
    return {
      ...node,
      x: centerX + radius * Math.cos(angle),
      y: centerY + radius * Math.sin(angle),
    };
  });

  const nodeMap = Object.fromEntries(positionedNodes.map((n) => [n.id, n]));

  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("class", "graph-svg");
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

  edges.forEach((edge) => {
    const source = nodeMap[edge.source];
    const target = nodeMap[edge.target];
    if (!source || !target) return;

    const line = document.createElementNS(svgNS, "line");
    line.setAttribute("x1", source.x);
    line.setAttribute("y1", source.y);
    line.setAttribute("x2", target.x);
    line.setAttribute("y2", target.y);
    line.setAttribute("class", "graph-edge");
    svg.appendChild(line);
  });

  positionedNodes.forEach((node) => {
    const group = document.createElementNS(svgNS, "g");

    const circle = document.createElementNS(svgNS, "circle");
    circle.setAttribute("cx", node.x);
    circle.setAttribute("cy", node.y);
    circle.setAttribute("r", node.type === "target" ? 26 : 20);
    circle.setAttribute("class", `graph-node ${node.type}`);
    group.appendChild(circle);

    const label = document.createElementNS(svgNS, "text");
    label.setAttribute("x", node.x);
    label.setAttribute("y", node.y + 36);
    label.setAttribute("class", "graph-node-label");
    label.textContent = node.label.length > 22 ? node.label.slice(0, 22) + "…" : node.label;
    group.appendChild(label);

    svg.appendChild(group);
  });

  graphRoot.innerHTML = "";
  graphRoot.appendChild(svg);
});