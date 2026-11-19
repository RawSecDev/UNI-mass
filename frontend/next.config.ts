import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // NOTE: no trailingSlash — the preview proxy strips slashes, which caused a
  // 308 redirect loop. Django's ApiSlashMiddleware repairs slashes internally.
  allowedDevOrigins: ["127.0.0.1"],
  async rewrites() {
    const api = process.env.API_INTERNAL_URL ?? "http://localhost:8001";
    return [{ source: "/api/:path*", destination: `${api}/api/:path*` }];
  },
};

export default nextConfig;
