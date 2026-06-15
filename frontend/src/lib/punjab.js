/**
 * Real Punjab district polygons (simplified, ~3-decimal precision).
 * Source: derived from the public GADM-style india_districtsLowRes simplified gist.
 */
import REAL_GEO from "./punjab_districts.geo.json";

const CENTROIDS = {
  2:  [74.87, 31.63],  // Amritsar
  3:  [74.95, 30.21],  // Bathinda
  4:  [74.61, 30.92],  // Ferozepur
  5:  [75.41, 32.04],  // Gurdaspur
  6:  [75.91, 31.53],  // Hoshiarpur
  7:  [75.58, 31.33],  // Jalandhar
  8:  [75.38, 31.38],  // Kapurthala
  9:  [75.85, 30.90],  // Ludhiana
  10: [75.39, 29.99],  // Mansa
  11: [75.17, 30.82],  // Moga
  12: [76.39, 30.34],  // Patiala
  13: [75.84, 30.25],  // Sangrur
};

// Decorate features with a label centroid (for label layer)
const features = REAL_GEO.features.map((f) => ({
  ...f,
  properties: {
    ...f.properties,
    label_lng: CENTROIDS[f.properties.district_id]?.[0] ?? null,
    label_lat: CENTROIDS[f.properties.district_id]?.[1] ?? null,
  },
}));

export const PUNJAB_GEOJSON = { type: "FeatureCollection", features };

// Label-only point collection for placing district names
export const PUNJAB_LABELS = {
  type: "FeatureCollection",
  features: Object.entries(CENTROIDS).map(([id, [lng, lat]]) => {
    const f = features.find((x) => x.properties.district_id === Number(id));
    return {
      type: "Feature",
      properties: { district_id: Number(id), district_name: f?.properties.district_name || "" },
      geometry: { type: "Point", coordinates: [lng, lat] },
    };
  }),
};

export const PUNJAB_CENTER = [75.5, 30.85];
