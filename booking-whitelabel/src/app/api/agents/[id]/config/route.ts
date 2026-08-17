import { NextResponse } from "next/server";
import { getAgentConfig } from "@/lib/db";

export const runtime = "nodejs";

export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const config = getAgentConfig(Number(id));

  if (!config) {
    return NextResponse.json({ error: "Agente nao encontrado." }, { status: 404 });
  }

  return NextResponse.json({
    agent: config.agent,
    fields: config.fields.map((field) => ({
      id: field.id,
      agent_id: field.agent_id,
      flow: field.flow,
      field_key: field.field_key,
      endpoint_key: field.endpoint_key,
      field_type: field.field_type,
      label: field.label,
      question: field.question,
      question_pt_br: field.question_pt_br,
      question_pt_pt: field.question_pt_pt,
      question_en_us: field.question_en_us,
      required: Boolean(field.required),
      sort_order: field.sort_order,
    })),
    endpoints: config.endpoints,
  });
}
