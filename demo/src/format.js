export const number = v => v.toLocaleString("en-US");

// Times are minutes after 00:00 UTC. Eastern time is four hours behind UTC in July.
export function time(minute) {
  const t = (((minute - 240) % 1440) + 1440) % 1440, h = Math.floor(t / 60);
  return `${h % 12 || 12}:${String(Math.floor(t % 60)).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`;
}

export const dayName = minute => (minute < 1680 ? "July 10" : "July 11");
