import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Never redirect on trailing slashes — browsers cache 308s permanently,
  // so both /path and /path/ must serve directly. Django middleware handles it.
  skipTrailingSlashRedirect: true,
  allowedDevOrigins: ["127.0.0.1"],
  async rewrites() {
    const api = process.env.API_INTERNAL_URL ?? "http://localhost:8001";
    return [
      { source: "/api/:path*", destination: `${api}/api/:path*` },
      // Django admin proxied in-domain (mounted as sysadmin/ so it doesn't
      // collide with the app's own /admin config page)
      { source: "/sysadmin/:path*", destination: `${api}/sysadmin/:path*` },
      { source: "/static/:path*", destination: `${api}/static/:path*` },
    ];
  },
};

export default nextConfig;
