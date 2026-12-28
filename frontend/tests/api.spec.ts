import { expect, test } from "@playwright/test";
import { normalizeApiBase } from "../src/services/api";

test("backend origin and API URLs resolve to the same endpoint prefix", () => {
  for (const base of [
    "https://driveweatherbackend.vercel.app",
    "https://driveweatherbackend.vercel.app/",
    "https://driveweatherbackend.vercel.app/api",
    " https://driveweatherbackend.vercel.app/api/ ",
  ]) {
    expect(normalizeApiBase(base) + "/places/").toBe(
      "https://driveweatherbackend.vercel.app/api/places/",
    );
  }
  for (const base of [undefined, "", " ", "/api", "/api/"]) {
    expect(normalizeApiBase(base) + "/health/").toBe("/api/health/");
  }
});
