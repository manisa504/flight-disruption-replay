// Draws the United States outline and the airport positions once. Run "npm run map" after the data changes.
// Boundaries: US Census Bureau, through the us-atlas package.
import { readFileSync, writeFileSync } from "node:fs";
import { geoAlbersUsa, geoPath } from "d3-geo";
import { feature, mesh } from "topojson-client";

const us = JSON.parse(readFileSync("node_modules/us-atlas/states-10m.json"));
const { airports } = JSON.parse(readFileSync("src/replay.json"));
const nation = feature(us, us.objects.nation);
const projection = geoAlbersUsa().fitExtent([[8, 8], [892, 552]], nation);
const path = geoPath(projection).digits(0);
// Keep only outline rings that are large enough to see.
const land = path(nation).split("M").filter(r => r.length > 60).map(r => "M" + r).join("");
const points = Object.fromEntries(airports.map(([code, lat, lon]) => [code, projection([lon, lat])?.map(v => Math.round(v * 10) / 10) ?? null]));
writeFileSync("src/map.json", JSON.stringify({ land, borders: path(mesh(us, us.objects.states, (a, b) => a !== b)), points }) + "\n");
console.log("Airports outside the map:", Object.keys(points).filter(k => !points[k]).join(" ") || "none");
