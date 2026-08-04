import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Isolate LexiGuard build artifacts from stale caches left by other Next processes.
  distDir: ".lexiguard-build",
  output: "standalone",
  reactStrictMode: true,
};

export default nextConfig;
