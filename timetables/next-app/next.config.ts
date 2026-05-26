import type { NextConfig } from "next";
import fs from "fs";
import path from "path";

const nextConfig: NextConfig = {
  async rewrites() {
    const backendUrl = process.env.BACKEND_URL;
    if (backendUrl) {
      console.log(`[NextConfig] Routing /timetables/* to cloud backend: ${backendUrl}/timetables/*`);
      return [
        {
          source: "/timetables/:path*",
          destination: `${backendUrl}/timetables/:path*`,
        },
      ];
    }

    // Local fallback: read port from server_port.txt if it exists
    try {
      const portPath = path.join(process.cwd(), "..", "server_port.txt");
      if (fs.existsSync(portPath)) {
        const portStr = fs.readFileSync(portPath, "utf-8").trim();
        const port = parseInt(portStr, 10);
        if (port) {
          console.log(`[NextConfig] Routing /timetables/* to local python server on port ${port}`);
          return [
            {
              source: "/timetables/:path*",
              destination: `http://localhost:${port}/timetables/:path*`,
            },
          ];
        }
      }
    } catch (err) {
      console.warn("Could not load local python server port for rewrites:", err);
    }

    return [];
  },
};

export default nextConfig;
export { nextConfig };
