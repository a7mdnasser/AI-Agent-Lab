import { useMemo } from "react";

function smoothPath(points) {
  if (points.length < 2) return "";
  let d = `M ${points[0][0]} ${points[0][1]}`;
  for (let i = 1; i < points.length; i++) {
    const [x0, y0] = points[i - 1];
    const [x1, y1] = points[i];
    const cx = (x0 + x1) / 2;
    d += ` C ${cx} ${y0}, ${cx} ${y1}, ${x1} ${y1}`;
  }
  return d;
}

export default function Reports({ stats, user }) {
  const W = 260, H = 130, PAD = 12;
  const pts = useMemo(() => {
    const data = stats.latencies.slice(-8);
    if (data.length < 2) return [];
    const max = Math.max(...data), min = Math.min(...data);
    const span = max - min || 1;
    return data.map((v, i) => [
      PAD + (i * (W - PAD * 2)) / (data.length - 1),
      H - PAD - ((v - min) / span) * (H - PAD * 2),
    ]);
  }, [stats.latencies]);

  const last = pts[pts.length - 1];
  const lastMs = stats.latencies[stats.latencies.length - 1];

  const groundedPct = stats.rag ? Math.round((stats.grounded / stats.rag) * 100) : 0;
  const R = 52, C = 2 * Math.PI * R;

  return (
    <>
      <div className="profile">
        <div className="icon-btn" title="Queries">
          {stats.total}
        </div>
        <div className="avatar">{user.slice(0, 1).toUpperCase()}</div>
      </div>

      <section className="panel glass">
        <div className="card-title">
          Reports <small>response time</small>
        </div>
        {pts.length < 2 ? (
          <div className="empty" style={{ padding: "34px 0" }}>
            Send a few messages to see
            <br />
            response times here.
          </div>
        ) : (
          <div className="chart-wrap">
            <svg viewBox={`0 0 ${W} ${H}`} width="100%">
              {[0, 1, 2, 3].map((i) => (
                <line key={i} x1="0" x2={W} y1={PAD + (i * (H - PAD * 2)) / 3} y2={PAD + (i * (H - PAD * 2)) / 3} stroke="rgba(0,0,0,0.06)" />
              ))}
              <path d={smoothPath(pts)} fill="none" stroke="#16161a" strokeWidth="2.5" strokeLinecap="round" />
              {last && <circle cx={last[0]} cy={last[1]} r="5" fill="#fff" stroke="#16161a" strokeWidth="2.5" />}
            </svg>
            {last && (
              <div className="chart-tip" style={{ left: `${(last[0] / W) * 100}%`, top: `${(last[1] / H) * 100}%` }}>
                <small>Last query</small>
                {(lastMs / 1000).toFixed(1)}s
              </div>
            )}
          </div>
        )}
      </section>

      <section className="panel glass">
        <div className="card-title">
          Grounding <small>RAG answers</small>
        </div>
        <div className="donut">
          <svg width="150" height="150" viewBox="0 0 150 150">
            <circle cx="75" cy="75" r={R} fill="none" stroke="rgba(0,0,0,0.08)" strokeWidth="12" />
            <circle
              cx="75" cy="75" r={R} fill="none" stroke="#16161a" strokeWidth="12" strokeLinecap="round"
              strokeDasharray={`${(groundedPct / 100) * C} ${C}`} transform="rotate(-90 75 75)"
              style={{ transition: "stroke-dasharray .6s" }}
            />
          </svg>
          <div className="center">
            {groundedPct}
            <small>%</small>
          </div>
        </div>
        <div className="legend">
          <div style={{ "--c": "#16161a" }}>
            <span>RAG answers</span>
            <b>{stats.rag}</b>
          </div>
          <div style={{ "--c": "#8a8d99" }}>
            <span>Tool calls</span>
            <b>{stats.tools}</b>
          </div>
          <div style={{ "--c": "#cfd2dd" }}>
            <span>Chat</span>
            <b>{stats.chat}</b>
          </div>
        </div>
      </section>
    </>
  );
}
