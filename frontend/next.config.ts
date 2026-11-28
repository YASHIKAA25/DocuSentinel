import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Vercel manages its own Next.js output; Docker deployments use standalone.
  ...(process.env.VERCEL ? {} : { output: "standalone" as const }),
};

export default nextConfig;
