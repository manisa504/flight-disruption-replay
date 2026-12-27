import data from "./outlook.json";

const HUBS = { ATL: "Atlanta", MSP: "Minneapolis", DTW: "Detroit" };
const TOP = 50;
const hourName = local => { const h = +local.slice(11, 13); return `${h % 12 || 12} ${h < 12 ? "AM" : "PM"}`; };

export default function Outlook() {
  const saved = new Date(data.retrieved_utc).toLocaleString("en-US", { dateStyle: "long", timeStyle: "short", timeZone: "UTC" });
  return (
    <>
      <p className="lead">This outlook was saved on {saved} UTC. It is not live. It shows the share of departures that were expected to leave at least 15 minutes late over the next 24 hours.</p>
      {Object.entries(HUBS).map(([hub, name]) => {
        const hours = data.hours.filter(h => h.hub === hub);
        return (
          <section className="card" key={hub} aria-labelledby={hub}>
            <h2 id={hub}>{name}</h2>
            <div className="scroll" tabIndex="0" role="region" aria-label={`Hourly outlook for ${name}. Scroll sideways to see all hours.`}>
              <ol className="outlook">{hours.map(h => (
                <li key={h.utc} aria-label={`${hourName(h.local)}: ${h.late_pct} percent expected late, usually ${h.usual_pct} percent`}>
                  <span className="value">{h.late_pct}%</span>
                  <span className="column"><i className={h.late_pct > h.usual_pct ? "above" : ""} style={{ height: `${(100 * h.late_pct) / TOP}%` }} /><b style={{ bottom: `${(100 * h.usual_pct) / TOP}%` }} /></span>
                  <span>{hourName(h.local)}</span>
                </li>))}</ol>
            </div>
          </section>);
      })}
      <p className="keys"><span><i className="k late-k" /> Expected share, above the usual rate</span><span><i className="k plane-k" /> Expected share, at or below the usual rate</span><span><i className="k usual-k" /> Usual rate for that hub and hour</span></p>
      <section className="card"><h2>How accurate it is</h2>
        <p>On 365 past days that the model had not seen, it missed the hourly share by {data.accuracy.mean_miss_points} points on average. The usual rate missed by {data.accuracy.average_rate_miss_points} points. The gain is small, so one hour is not an exact number. The outlook never proposes a swap. {data.source}.</p></section>
    </>
  );
}
