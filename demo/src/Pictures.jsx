import { useEffect, useRef } from "react";
import data from "./replay.json";
import map from "./map.json";
import { number, time } from "./format.js";

const LATE = 15;
const point = a => map.points[data.airports[a][0]];
const timesOf = (i, key) => data.changed[key][i] ?? data.flights[i][5];

export function FlightMap({ now, step, rowsKey }) {
  const waiting = {}, planes = [], chosen = new Set(data.rows[rowsKey].flat());
  data.flights.forEach((f, i) => {
    const t = timesOf(i, rowsKey), a = point(f[1]), b = point(f[2]);
    if (!t || !a || !b) return;
    if (t[0] > now) {
      if (f[3] + LATE <= now) waiting[f[1]] = (waiting[f[1]] ?? 0) + 1;
    } else if (t[1] > now) {
      const p = (now - t[0]) / (t[1] - t[0]);
      planes.push({ i, x: a[0] + p * (b[0] - a[0]), y: a[1] + p * (b[1] - a[1]), turn: (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI, late: t[0] - f[3] >= LATE, mine: chosen.has(i) });
    }
  });
  planes.sort((p, q) => p.mine - q.mine || p.late - q.late);
  const storm = data.storm[step];
  return (
    <figure>
      <svg viewBox="0 0 900 560" role="img" aria-label={`Map at ${time(now)}. ${data.in_air[step]} flights are in the air and ${data.overdue[step]} have not left 15 minutes after their scheduled time.`}>
        <path className="land" d={map.land} /><path className="borders" d={map.borders} />
        {Object.entries(waiting).map(([a, n]) => <circle key={a} className="waiting" cx={point(a)[0]} cy={point(a)[1]} r={4 + 3.2 * Math.sqrt(n)} />)}
        {planes.map(p => <path key={p.i} className={`plane${p.late ? " late" : ""}${p.mine ? " mine" : ""}`} d="M6 0L-4 3.6L-2 0L-4 -3.6Z" style={{ transform: `translate(${p.x}px,${p.y}px) rotate(${p.turn}deg) scale(calc(var(--plane-size) * ${p.mine ? 1.9 : 1}))` }} />)}
        {data.hubs.map(h => { const [x, y] = map.points[h], wet = storm.includes(h);
          return <g key={h} className="hub"><rect x={x - 3} y={y - 3} width="6" height="6" /><text x={x + 10} y={y + 24}>{h}{wet ? ": thunderstorm" : ""}</text></g>; })}
      </svg>
      <figcaption>
        <span><i className="k plane-k" /> Left on time</span><span><i className="k late-k" /> Left 15 minutes late or more</span>
        <span><i className="k mine-k" /> One of the six swap aircraft</span><span><i className="k wait-k" /> Overdue flights still on the ground</span>
        <span className="counts">{number(data.in_air[step])} in the air, {number(data.overdue[step])} overdue on the ground with no action</span>
      </figcaption>
    </figure>
  );
}

const ROWS = Object.values(data.rows).flat(2);
const FROM = Math.floor((Math.min(...ROWS.map(i => data.flights[i][3])) - 20) / 60) * 60;
const TO = Math.ceil((Math.max(...Object.keys(data.rows).flatMap(k => data.rows[k].flat().map(i => Math.max(data.flights[i][4], timesOf(i, k)?.[1] ?? 0)))) + 20) / 60) * 60;
const WIDTH = 1040, LEFT = 74, ROW = 38, GAP = 14;
const x = t => LEFT + ((t - FROM) / (TO - FROM)) * (WIDTH - LEFT - 8);
const y = r => 28 + r * ROW + Math.floor(r / 2) * GAP;

// Put the flights of one aircraft in a line, using only what is known now.
function place(row, key, now) {
  let free = -Infinity;
  return row.map(i => {
    const f = data.flights[i], t = timesOf(i, key), cancelled = !t && f[3] <= now;
    if (cancelled) return { i, a: f[3], b: f[4], cancelled };
    const gone = Boolean(t) && t[0] <= now, a = gone ? t[0] : Math.max(f[3], free), planned = a + f[4] - f[3];
    const landed = gone && t[1] <= now;
    free = landed ? t[1] : Math.max(planned, now);
    return { i, t, gone, a, b: landed ? t[1] : gone ? now : planned };
  });
}

export function Timeline({ now, rowsKey }) {
  const hours = Array.from({ length: Math.floor((TO - FROM) / 120) + 1 }, (_, i) => FROM + i * 120);
  const height = y(6), box = useRef(null);
  useEffect(() => {            // keep the clock line in view on a narrow screen
    const e = box.current;
    e.scrollLeft = (x(now) / WIDTH) * e.scrollWidth - e.clientWidth / 2;
  }, [now]);
  return (
    <><div className="scroll" ref={box} tabIndex="0" role="region" aria-label="Timeline of six aircraft. Scroll sideways to see all hours.">
      <svg className="timeline" viewBox={`0 0 ${WIDTH} ${height}`} aria-hidden="true">
        {hours.map(h => <g key={h}><line className="grid" x1={x(h)} x2={x(h)} y1="18" y2={height - 8} /><text className="hour" x={x(h)} y="12">{time(h).replace(":00", "")}</text></g>)}
        {data.rows[rowsKey].map((row, r) => (
          <g key={r}>
            <text className="tail" x="0" y={y(r) + 19}>{data.tails[r]}</text>
            {place(row, rowsKey, now).map(({ i, t, a, b, gone, cancelled }) => {
              const f = data.flights[i], late = gone && t[0] - f[3] >= LATE;
              if (cancelled) return <line key={i} className="cancelled" x1={x(a)} x2={x(b)} y1={y(r) + 31} y2={y(r) + 31} />;
              const swapped = rowsKey[Math.floor(r / 2)] === "1" && !data.rows["000"][r].includes(i);
              const name = gone && t[1] <= now || !gone ? data.airports[f[2]][0] : "";
              return <g key={i} className={`flight${gone ? " gone" : t && f[3] + LATE <= now ? " held" : ""}${late ? " late" : ""}${swapped ? " swapped" : ""}`}>
                <rect x={x(a)} y={y(r)} width={Math.max(2, x(b) - x(a))} height="26" rx="3" />
                {x(b) - x(a) > 27 && <text x={(x(a) + x(b)) / 2} y={y(r) + 18}>{name}</text>}
              </g>;
            })}
          </g>))}
        {now >= FROM && now <= TO && <line className="now" x1={x(now)} x2={x(now)} y1="16" y2={height - 6} />}
      </svg>
      </div><p className="keys"><span><i className="k plane-k" /> Left on time</span><span><i className="k late-k" /> Left 15 minutes late or more</span><span><i className="k held-k" /> Overdue, not left yet</span><span><i className="k swap-k" /> Moved here by a swap</span><span><i className="k cancel-k" /> Cancelled</span></p></>
  );
}
