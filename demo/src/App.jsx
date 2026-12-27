import { useEffect, useState } from "react";
import data from "./replay.json";
import results from "./results.json";
import Outlook from "./Outlook.jsx";
import { FlightMap, Timeline } from "./Pictures.jsx";
import { dayName, number, time } from "./format.js";

const START = data.clock.findIndex(t => t >= data.swaps.at(-1).time);
const END = data.clock.length - 1;
const VIEWS = { replay: "Replay", tests: "Full test", outlook: "Weather outlook" };
const MOVED = data.swaps.find(s => s.actual === 0);
const METHODS = { simple_rule: "Simple rule", optimizer: "Optimizer", agent: "Gemini agent", perfect_foresight: "Perfect foresight" };

function Clock({ step, setStep }) {
  const [playing, setPlaying] = useState(false);
  useEffect(() => {
    if (!playing) return;
    if (step >= END) return setPlaying(false);
    const timer = setTimeout(() => setStep(step + 1), 280);
    return () => clearTimeout(timer);
  }, [playing, step]);
  const now = data.clock[step];
  return (
    <div className="clock">
      <button type="button" className="play" onClick={() => { if (step >= END) setStep(0); setPlaying(!playing); }}>{playing ? "Pause" : "Play"}</button>
      <div className="slider">
        <label htmlFor="clock">Clock <b>{time(now)}</b> Eastern time, {dayName(now)}</label>
        <input id="clock" type="range" min="0" max={END} value={step} aria-valuetext={`${time(now)} Eastern time`}
          onChange={e => { setPlaying(false); setStep(+e.target.value); }} />
      </div>
      <button type="button" className="finish" onClick={() => { setPlaying(false); setStep(END); }} disabled={step === END}>Go to the end of the day</button>
    </div>
  );
}

function Swap({ swap, n, on, toggle, now }) {
  const late = data.flights[swap.late], other = data.flights[swap.other], ready = now >= swap.time;
  const place = f => data.airports[f[2]][0];
  return (
    <li className={ready ? "" : "later"}>
      <div>
        <p className="swap-title">{swap.airport}, {time(swap.time)}: flights {late[0]} and {other[0]} trade aircraft</p>
        {ready
          ? <p>Flight {late[0]} to {place(late)} waits for an aircraft that is expected {swap.ready_late} minutes late. Flight {other[0]} to {place(other)} has the same type of aircraft.</p>
          : <p>The agent proposes this swap at {time(swap.time)}. Move the clock forward to decide.</p>}
        {ready && <p>Predicted saving: {number(swap.predicted)} minutes.{now >= data.clock[END] && <b> Real saving in the simulator: {number(swap.actual)} minutes.</b>}</p>}
      </div>
      <button type="button" role="switch" aria-checked={on} aria-label={`Swap flights ${late[0]} and ${other[0]}`} disabled={!ready} onClick={toggle}>{on ? "On" : "Off"}</button>
    </li>
  );
}

function Replay() {
  const [step, setStep] = useState(START);
  const [on, setOn] = useState([false, false, false]);
  const now = data.clock[step];
  const key = data.swaps.map((s, i) => (on[i] && s.time <= now ? "1" : "0")).join("");
  const plain = data.delay_so_far["000"][step], mine = data.delay_so_far[key][step], end = step === END;
  return (
    <>
      <p className="lead">Thunderstorms reached Atlanta on July 10, 2026. This is Delta's real day from federal records. Move the clock, watch late aircraft pass their delay to the next flight, and switch three of the agent's swaps on or off.</p>
      <div className="stage">
        <section className="card map" aria-label="Map of flights">
          <FlightMap now={now} step={step} rowsKey={key} />
          <Clock step={step} setStep={setStep} />
        </section>
        <section className="card" aria-label="Delay and swaps">
          <div className="score" aria-live="polite">
            <div><span>Delay so far, no action</span><b>{number(plain)}</b> minutes</div>
            <div><span>Delay so far, with your swaps</span><b className="mine">{number(mine)}</b> minutes</div>
          </div>
          <p className="verdict">{!key.includes("1") ? "No swap is on, so the two totals are equal."
            : plain === mine ? "The swaps you switched on have not changed the total yet."
            : `Your swaps have ${mine < plain ? "saved" : "added"} ${number(Math.abs(plain - mine))} minutes so far.`}{end && " This is the end of the day."}</p>
          <ul className="swaps">{data.swaps.map((s, i) =>
            <Swap key={i} n={i} swap={s} on={on[i]} now={now} toggle={() => setOn(on.map((v, j) => (j === i ? !v : v)))} />)}</ul>
        </section>
      </div>
      <section className="card" aria-labelledby="six">
        <h2 id="six">The six aircraft in these swaps</h2>
        <p>Each row is one aircraft. Its flights follow each other, so one late arrival delays everything to the right. An outline shows a flight that has not left yet. It sits at its scheduled time, or after the previous flight when that one is late.</p>
        <Timeline now={now} rowsKey={key} />
      </section>
      <section className="card" aria-labelledby="means">
        <h2 id="means">What this day shows</h2>
        <p>These three swaps save {number(data.totals["000"] - data.totals["111"])} of {number(data.totals["000"])} minutes. One of them was predicted to save {number(Math.max(...data.swaps.map(s => s.predicted)))} minutes and saved nothing. It only moved the delay: flight {data.flights[MOVED.late][0]} left {-MOVED.leaves[0]} minutes earlier, and flight {data.flights[MOVED.other][0]} left {MOVED.leaves[1]} minutes later. All {data.all_swaps.count} swaps that the agent made on this day save {number(data.totals["000"] - data.all_swaps.total)} minutes, which is {(100 * (1 - data.all_swaps.total / data.totals["000"])).toFixed(1)} percent.</p>
        <p>The day is the one where the agent's saving was closest to its average over ten development days. The three swaps had the largest predicted savings. Neither choice used the real outcome of a swap.</p>
        <p>{data.limits}</p>
      </section>
    </>
  );
}

function Table({ part }) {
  const most = 6;
  return (
    <table>
      <thead><tr><th scope="col">Method</th><th scope="col">Delay saved</th><th scope="col">Likely daily range</th><th scope="col">Better days</th></tr></thead>
      <tbody>{Object.entries(part.methods).map(([m, v]) => (
        <tr key={m}><th scope="row">{METHODS[m]}</th>
          <td><span className="bar" style={{ width: `${(100 * v.saved_pct_of_all) / most / 2}%` }} /> {v.saved_pct_of_all.toFixed(2)}%</td>
          <td>{v.daily_saved_pct_interval.map(x => x.toFixed(2)).join(" to ")}%</td><td>{v.days_better} of {part.days}</td></tr>))}</tbody>
    </table>
  );
}

function Tests() {
  return (
    <>
      <p className="lead">Swaps chosen by a standard optimizer cut delay on all 20 held out storm days, but only by 2.45 percent. On the development days the optimizer did as well as the Gemini agent.</p>
      <section className="card"><h2>Held out test: {results.held_out.days} storm days, scored once</h2><Table part={results.held_out} />
        <p>No language model was called on these days, so there is no agent result here. The model budget was closed before this test.</p></section>
      <section className="card"><h2>Development days: {results.development.days} storm days</h2><Table part={results.development} />
        <p>The agent and the optimizer are too close to separate. The project cannot claim that the agent is better.</p></section>
      <section className="card"><h2>How to read these numbers</h2>
        <p>Perfect foresight knows every later delay. No one can do that in real life, so it shows the most that these limited swaps could save.</p>
        <p>All methods are compared inside one simulator, and code approved every legal swap. The recorded day already includes the airline's own swaps, so these results do not show that anyone could beat its controllers.</p></section>
    </>
  );
}

export default function App() {
  const [view, setView] = useState("replay");
  return (
    <>
      <header>
        <h1>Disruption Replay</h1>
        <nav aria-label="Views">{Object.entries(VIEWS).map(([k, name]) =>
          <button key={k} type="button" aria-current={view === k ? "page" : undefined} onClick={() => setView(k)}>{name}</button>)}</nav>
      </header>
      <p className="notice">This is a demo with sample data: one stored day, with results calculated in advance. It is a research demo and not an operational aviation tool.</p>
      <main>{view === "replay" ? <Replay /> : view === "tests" ? <Tests /> : <Outlook />}</main>
      <footer>By Manisha Shah. Flight records: Bureau of Transportation Statistics. Aircraft types: FAA registry. Observed weather and past airport forecasts: Iowa Environmental Mesonet. Outlook weather: Open-Meteo.com (CC BY 4.0). Map: US Census Bureau. None of these sources, and no airline, endorses this project.</footer>
    </>
  );
}
