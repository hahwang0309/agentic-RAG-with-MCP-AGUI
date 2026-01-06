import { CopilotRuntime, EmptyAdapter, copilotRuntimeNextJSAppRouterEndpoint } from "@copilotkit/runtime";
import { NextRequest } from "next/server";

// Define RouteContext type if it's not globally available
type RouteContext = { params: any };

const handleRequestInternal = async (req: NextRequest, ctx: RouteContext) => {
  const runtime = new CopilotRuntime({
    remoteEndpoints: [{
      url: process.env.ORCHESTRATION_SERVICE_URL || "http://orchestration:8001/copilotkit"
    }],
  });

  const serviceAdapter = new EmptyAdapter();

  const { handleRequest } = copilotRuntimeNextJSAppRouterEndpoint({
    runtime,
    serviceAdapter,
    endpoint: "/api/copilotkit",
  });

  return handleRequest(req as any, ctx);
};

// 🚀 POST(대화)와 GET(정보 조회) 입구를 모두 열어줍니다.
export const POST = async (req: NextRequest, { params }: any) => {
  const resolvedParams = await params;
  console.log("🔍 [Debug] POST resolved params:", resolvedParams);
  return handleRequestInternal(req, { params: resolvedParams });
};

export const GET = async (req: NextRequest, { params }: any) => {
  const resolvedParams = await params;
  console.log("🔍 [Debug] GET resolved params:", resolvedParams);
  return handleRequestInternal(req, { params: resolvedParams });
};