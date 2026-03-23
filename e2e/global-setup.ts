import { execSync } from "child_process";
import path from "path";
import fs from "fs";

export default async function globalSetup() {
  const authDir = path.join(__dirname, ".auth");
  if (!fs.existsSync(authDir)) {
    fs.mkdirSync(authDir, { recursive: true });
  }

  // Seed MongoDB with test users and tasks (run via uv to get pymongo)
  const backendDir = path.join(__dirname, "..", "backend", "fa-w");
  const seedScript = path.join(__dirname, "seed_mongo_tasks.py");
  console.log("Seeding MongoDB test database...");
  execSync(`uv run --with pymongo python ${seedScript}`, {
    cwd: backendDir,
    stdio: "inherit",
  });
}
