// Railway settings for this service, read by the Railway CLI (`railway config plan`
// and `railway config apply`). Pushing this file changes nothing on Railway.
//
// railway.toml still sets these until this file is applied, so keep the two the
// same until then. Railway stops reading railway.toml on 2027-01-01.
import { defineRailway, project, service } from "railway/iac";

// The project holds the other goblins too. A named partial only owns the
// service below, so applying this file leaves the rest of the project alone.
export const partial = "macro";

export default defineRailway(() => {
  const macro = service("macro", {
    build: { builder: "DOCKERFILE" },
    healthcheck: "/healthz",
    healthcheckTimeout: 30,
  });

  // Variables stay in Railway: this file never reads or writes them.
  return project("creekmasons-pilot", {
    variables: { managed: false },
    resources: [macro],
  });
});
