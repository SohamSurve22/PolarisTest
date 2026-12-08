import { useEffect, useMemo, useState } from "react";
import dagre from "@dagrejs/dagre";
import NodeDetailPanel from "./NodeDetailPanel.jsx";
import {
  Background,
  Controls,
  Handle,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
} from "@xyflow/react";

const PILL_HEIGHT = 40;

function pillSize(label, hasChildren) {
  const text = String(label || "");
  const extra = hasChildren ? 22 : 0;
  const width = Math.min(320, Math.max(132, Math.round(text.length * 7.5) + 28 + extra));
  return { width, height: PILL_HEIGHT };
}

function childMap(edges) {
  const map = new Map();
  for (const edge of edges) {
    if (!map.has(edge.source)) {
      map.set(edge.source, []);
    }
    map.get(edge.source).push(edge.target);
  }
  return map;
}

function parentMap(edges) {
  const map = new Map();
  for (const edge of edges) {
    map.set(edge.target, edge.source);
  }
  return map;
}

function hiddenIds(collapsed, edges) {
  const children = childMap(edges);
  const hidden = new Set();
  function walk(id) {
    for (const child of children.get(id) || []) {
      hidden.add(child);
      walk(child);
    }
  }
  collapsed.forEach(walk);
  return hidden;
}

function initialCollapsed(graph) {
  const edges = graph?.edges || [];
  const parents = parentMap(edges);
  const children = childMap(edges);
  const collapsed = new Set();
  for (const node of graph?.nodes || []) {
    const kids = children.get(node.id) || [];
    if (kids.length > 0 && parents.has(node.id)) {
      collapsed.add(node.id);
    }
  }
  return collapsed;
}

function ancestorsOf(id, edges) {
  const parents = parentMap(edges);
  const chain = [];
  let current = id;
  while (parents.has(current)) {
    current = parents.get(current);
    chain.push(current);
  }
  return chain;
}

function OrbitNode({ data }) {
  const sizeClass = data.hub ? " is-hub" : data.cluster ? " is-cluster" : data.chunk ? " is-chunk" : "";
  const selectedClass = data.selected ? " is-selected" : "";
  const status = data.status || "neutral";
  return (
    <div
      className={`orbit${sizeClass}${selectedClass} orbit--${status}`}
      title={data.label}
      style={{ width: data.width, height: data.height }}
      aria-expanded={data.hasChildren ? !data.collapsed : undefined}
    >
      <Handle type="target" position={Position.Left} id="t-left" className="orbit-handle" />
      <Handle type="source" position={Position.Right} id="s-right" className="orbit-handle" />

      <span className="orbit-label">{data.label}</span>

      {data.hasChildren ? (
        <span className={`orbit-chevron${data.collapsed ? "" : " is-open"}`} aria-hidden="true" />
      ) : null}
    </div>
  );
}

const nodeTypes = { orbit: OrbitNode };

function FitSelected({ selectedId, panToken }) {
  const { fitView, getNode } = useReactFlow();
  useEffect(() => {
    if (!selectedId || !panToken) {
      return undefined;
    }
    let attempts = 0;
    let timer = 0;
    function tryFit() {
      const node = getNode(selectedId);
      if (node) {
        fitView({ nodes: [node], padding: 0.75, duration: 280 });
        return;
      }
      if (attempts < 8) {
        attempts += 1;
        timer = window.setTimeout(tryFit, 40);
      }
    }
    tryFit();
    return () => window.clearTimeout(timer);
  }, [selectedId, panToken, fitView, getNode]);
  return null;
}

function FitBranch({ nodeIds, token }) {
  const { fitView, getNode } = useReactFlow();
  useEffect(() => {
    if (!token || !nodeIds?.length) {
      return undefined;
    }
    let attempts = 0;
    let timer = 0;
    function tryFit() {
      const found = nodeIds.map((id) => getNode(id)).filter(Boolean);
      if (found.length === nodeIds.length || attempts >= 8) {
        if (found.length) {
          fitView({ nodes: found, padding: 0.35, duration: 450 });
        }
        return;
      }
      attempts += 1;
      timer = window.setTimeout(tryFit, 40);
    }
    timer = window.setTimeout(tryFit, 40);
    return () => window.clearTimeout(timer);
  }, [token, nodeIds, fitView, getNode]);
  return null;
}

function FitOnFullscreen({ isFullscreen }) {
  const { fitView } = useReactFlow();
  useEffect(() => {
    const timer = window.setTimeout(() => {
      fitView({ padding: 0.18, duration: 250 });
    }, 80);
    return () => window.clearTimeout(timer);
  }, [isFullscreen, fitView]);
  return null;
}

function treeLayout(graph, collapsed, selectedId) {
  const rawNodes = graph?.nodes || [];
  const rawEdges = graph?.edges || [];
  if (!rawNodes.length) {
    return { nodes: [], edges: [] };
  }
  const hidden = hiddenIds(collapsed, rawEdges);
  const visible = rawNodes.filter((node) => !hidden.has(node.id));
  const visibleIds = new Set(visible.map((node) => node.id));
  const visibleEdges = rawEdges.filter(
    (edge) => visibleIds.has(edge.source) && visibleIds.has(edge.target),
  );
  const children = childMap(rawEdges);

  const dag = new dagre.graphlib.Graph();
  dag.setGraph({ rankdir: "LR", nodesep: 28, ranksep: 96, marginx: 28, marginy: 28 });
  dag.setDefaultEdgeLabel(() => ({}));
  const sizes = new Map();
  visible.forEach((node) => {
    const kids = children.get(node.id) || [];
    const size = pillSize(node.title || node.id, kids.length > 0);
    sizes.set(node.id, size);
    dag.setNode(node.id, size);
  });
  visibleEdges.forEach((edge) => {
    dag.setEdge(edge.source, edge.target);
  });
  dagre.layout(dag);

  const nodes = visible.map((node) => {
    const placed = dag.node(node.id);
    const size = sizes.get(node.id);
    const hub = node.kind === "document" || node.extra?.role === "ideal_hub";
    const kids = children.get(node.id) || [];
    return {
      id: node.id,
      type: "orbit",
      className: "mindmap-node",
      selected: node.id === selectedId,
      position: { x: (placed?.x || 0) - size.width / 2, y: (placed?.y || 0) - size.height / 2 },
      data: {
        label: node.title || node.id,
        width: size.width,
        height: size.height,
        status: node.status,
        hub,
        cluster: node.kind === "cluster" && !hub,
        chunk: node.kind === "law_chunk",
        entity: node.kind === "entity",
        data: node.kind === "data",
        practice: node.kind === "practice",
        raw: node,
        hasChildren: kids.length > 0,
        collapsed: collapsed.has(node.id),
      },
    };
  });
  const edges = visibleEdges.map((edge) => ({
    id: `${edge.source}-${edge.target}-${edge.type}`,
    source: edge.source,
    target: edge.target,
    sourceHandle: "s-right",
    targetHandle: "t-left",
    type: "default",
    style: {
      stroke: "color-mix(in srgb, var(--border) 75%, #9eb0c8)",
      strokeWidth: 1.4,
    },
  }));
  return { nodes, edges };
}

export default function GraphBoard({
  title,
  hint,
  tone = "user",
  graph,
  selectedId,
  panToken = 0,
  onSelect,
  selected,
  analysis,
  onClearSelection,
  graphMode,
  onToggleGraphMode,
  hasJevData,
}) {
  const graphKey = (graph?.nodes || []).map((node) => node.id).join("|");
  const [collapsed, setCollapsed] = useState(() => initialCollapsed(graph));
  const [graphStamp, setGraphStamp] = useState(graphKey);
  const [fit, setFit] = useState({ id: null, token: 0 });
  const [isFullscreen, setIsFullscreen] = useState(false);

  if (graphStamp !== graphKey) {
    setGraphStamp(graphKey);
    setCollapsed(initialCollapsed(graph));
    setFit({ id: null, token: 0 });
  }

  useEffect(() => {
    if (!isFullscreen) return;
    function onKeyDown(e) {
      if (e.key === "Escape") {
        setIsFullscreen(false);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isFullscreen]);

  useEffect(() => {
    if (!selectedId || !graph?.edges?.length) {
      return;
    }
    const toOpen = ancestorsOf(selectedId, graph.edges);
    if (!toOpen.length) {
      return;
    }
    setCollapsed((current) => {
      if (toOpen.every((id) => !current.has(id))) {
        return current;
      }
      const next = new Set(current);
      toOpen.forEach((id) => next.delete(id));
      return next;
    });
  }, [selectedId, graphKey]);

  function onToggle(id) {
    setCollapsed((current) => {
      const next = new Set(current);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
    setFit((current) => ({ id, token: current.token + 1 }));
  }

  const { nodes, edges } = useMemo(
    () => treeLayout(graph, collapsed, selectedId),
    [graph, collapsed, selectedId],
  );
  const fitIds = useMemo(() => {
    if (!fit.id || !graph?.edges) {
      return [];
    }
    const parent = parentMap(graph.edges).get(fit.id);
    const kids = childMap(graph.edges).get(fit.id) || [];
    const hidden = hiddenIds(collapsed, graph.edges);
    const visibleKids = kids.filter((kid) => !hidden.has(kid));
    return [...new Set([parent, fit.id, ...visibleKids].filter(Boolean))];
  }, [fit.id, collapsed, graph]);
  const empty = !graph?.nodes?.length;
  return (
    <section className={`board tone-${tone}${isFullscreen ? " is-fullscreen" : ""}`}>
      <div className="board-overlay">
        <div className="board-header-left">
          <div className="board-badge" title={hint}>
            <span className="pulse-dot" />
            {title}
            {isFullscreen ? <span className="fullscreen-badge">FULLSCREEN</span> : null}
          </div>
          {onToggleGraphMode ? (
            <div className="graph-mode-toggle" role="group" aria-label="Graph view mode">
              <button
                id="graph-mode-path-a"
                className={`graph-mode-btn${!graphMode || graphMode === "path-a" ? " is-active" : ""}`}
                type="button"
                onClick={() => graphMode !== "path-a" && onToggleGraphMode()}
                aria-pressed={!graphMode || graphMode === "path-a"}
                title="Path A — standard compliance analysis"
              >
                Path A
              </button>
              <button
                id="graph-mode-jev"
                className={`graph-mode-btn${graphMode === "jev" ? " is-active" : ""}${!hasJevData ? " is-dim" : ""}`}
                type="button"
                onClick={() => graphMode !== "jev" && onToggleGraphMode()}
                aria-pressed={graphMode === "jev"}
                title={hasJevData ? "Jev — second-opinion AI view" : "Jev data not yet available"}
              >
                Jev
                {!hasJevData && <span className="graph-mode-badge">–</span>}
              </button>
            </div>
          ) : null}
          {isFullscreen ? (
            <button
              className="btn-exit-fullscreen"
              type="button"
              onClick={() => setIsFullscreen(false)}
              title="Exit Full Screen (Esc)"
            >
              <span className="material-symbols-outlined">fullscreen_exit</span>
              Exit Full Screen
            </button>
          ) : null}
        </div>
      </div>
      <div className="flow">
        {empty ? (
          <div className="empty-state">No graph yet.</div>
        ) : (
          <ReactFlowProvider>
            <ReactFlow
              nodes={nodes}
              edges={edges}
              nodeTypes={nodeTypes}
              fitView
              fitViewOptions={{ padding: 0.18 }}
              minZoom={0.08}
              maxZoom={3}
              zoomOnScroll={false}
              preventScrolling={false}
              panOnScroll={false}
              onNodeClick={(_, node) => {
                onSelect(node.data.raw);
                if (node.data.hasChildren) {
                  onToggle(node.id);
                }
              }}
              nodesConnectable={false}
              proOptions={{ hideAttribution: true }}
            >
              <FitSelected selectedId={selectedId} panToken={panToken} />
              <FitBranch nodeIds={fitIds} token={fit.token} />
              <FitOnFullscreen isFullscreen={isFullscreen} />
              <Background
                variant="dots"
                gap={22}
                size={1.2}
                color="color-mix(in srgb, var(--border) 40%, transparent)"
              />
              <Controls
                position="top-right"
                showInteractive={false}
                onFitView={() => setIsFullscreen((prev) => !prev)}
              />
            </ReactFlow>
          </ReactFlowProvider>
        )}
        {selected ? (
          <NodeDetailPanel
            selected={selected}
            analysis={analysis}
            onClose={onClearSelection}
            graphMode={graphMode}
          />
        ) : null}
      </div>
    </section>
  );
}
