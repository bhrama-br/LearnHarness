"use client";

import { useState } from "react";
import type { AgentField } from "@/lib/db";

type Flow = "booking" | "cancel";

type FieldRow = {
  id: string;
  endpointKey: string;
  label: string;
  fieldType: string;
  questionPtBr: string;
  questionPtPt: string;
  questionEnUs: string;
  required: boolean;
};

const fieldTypes = [
  ["text", "Texto"],
  ["name", "Nome"],
  ["phone", "Telefone"],
  ["email", "Email"],
  ["party_size", "Quantidade"],
  ["date", "Data"],
  ["time", "Horario"],
  ["reservation_code", "Codigo de reserva"],
];

function defaultRows(flow: Flow): FieldRow[] {
  if (flow === "cancel") {
    return [
      {
        id: "cancel-reservation-code",
        endpointKey: "reservation_code",
        label: "Codigo da reserva",
        fieldType: "reservation_code",
        questionPtBr: "Qual e o numero da reserva?",
        questionPtPt: "Qual e o numero da reserva?",
        questionEnUs: "What is the reservation code?",
        required: true,
      },
    ];
  }

  return [
    {
      id: "booking-customer-name",
      endpointKey: "customer_name",
      label: "Nome",
      fieldType: "name",
      questionPtBr: "Qual e o seu nome?",
      questionPtPt: "Qual e o seu nome?",
      questionEnUs: "What is your name?",
      required: true,
    },
    {
      id: "booking-customer-phone",
      endpointKey: "customer_phone",
      label: "Telefone",
      fieldType: "phone",
      questionPtBr: "Qual telefone de contato?",
      questionPtPt: "Qual e o telefone de contacto?",
      questionEnUs: "What phone number should I use?",
      required: true,
    },
    {
      id: "booking-customer-email",
      endpointKey: "customer_email",
      label: "Email",
      fieldType: "email",
      questionPtBr: "Qual email devo associar a reserva?",
      questionPtPt: "Qual e o email associado a reserva?",
      questionEnUs: "What email should I attach to the reservation?",
      required: true,
    },
    {
      id: "booking-party-size",
      endpointKey: "party_size",
      label: "Quantidade",
      fieldType: "party_size",
      questionPtBr: "Para quantas pessoas sera a reserva?",
      questionPtPt: "Para quantas pessoas sera a reserva?",
      questionEnUs: "How many people is the reservation for?",
      required: true,
    },
    {
      id: "booking-reservation-date",
      endpointKey: "reservation_date",
      label: "Data",
      fieldType: "date",
      questionPtBr: "Qual data deseja reservar?",
      questionPtPt: "Qual e a data pretendida?",
      questionEnUs: "What date would you like?",
      required: true,
    },
    {
      id: "booking-reservation-time",
      endpointKey: "reservation_time",
      label: "Horario",
      fieldType: "time",
      questionPtBr: "Qual horario prefere?",
      questionPtPt: "Qual horario prefere?",
      questionEnUs: "What time would you like?",
      required: true,
    },
  ];
}

function rowsFromConfig(flow: Flow, fields: AgentField[]): FieldRow[] {
  const rows = fields
    .filter((field) => field.flow === flow)
    .map((field) => ({
      id: `${flow}-${field.id}`,
      endpointKey: field.endpoint_key || field.field_key,
      label: field.label,
      fieldType: field.field_type || "text",
      questionPtBr: field.question_pt_br || field.question,
      questionPtPt: field.question_pt_pt || field.question,
      questionEnUs: field.question_en_us || field.question,
      required: Boolean(field.required),
    }));

  return rows.length ? rows : defaultRows(flow);
}

export function FieldEditor({ flow, title, description, fields }: { flow: Flow; title: string; description: string; fields: AgentField[] }) {
  const [rows, setRows] = useState(() => rowsFromConfig(flow, fields));

  function addRow() {
    setRows((currentRows) => [
      ...currentRows,
      {
        id: `${flow}-${Date.now()}`,
        endpointKey: "",
        label: "",
        fieldType: "text",
        questionPtBr: "",
        questionPtPt: "",
        questionEnUs: "",
        required: true,
      },
    ]);
  }

  function removeRow(id: string) {
    setRows((currentRows) => currentRows.filter((row) => row.id !== id));
  }

  return (
    <section className="flow-box">
      <input type="hidden" name={`${flow}_field_ids`} value={rows.map((row) => row.id).join(",")} />
      <div className="flow-box-header">
        <div>
          <p className="eyebrow">{flow === "booking" ? "Agendar" : "Cancelar"}</p>
          <h3>{title}</h3>
          <p className="helper">{description}</p>
        </div>
        <button className="secondary-button" type="button" onClick={addRow}>Adicionar campo</button>
      </div>

      <div className="dynamic-fields">
        {rows.map((row, index) => (
          <div className="dynamic-field" key={row.id}>
            <div className="field-row-top">
              <strong>Campo {index + 1}</strong>
              <button className="link-button" type="button" onClick={() => removeRow(row.id)}>Remover</button>
            </div>

            <div className="field-grid three">
              <label>
                Campo esperado pelo endpoint
                <input name={`${flow}_${row.id}_endpoint_key`} defaultValue={row.endpointKey} placeholder="customer_name" required />
              </label>
              <label>
                Rotulo no painel
                <input name={`${flow}_${row.id}_label`} defaultValue={row.label} placeholder="Nome" />
              </label>
              <label>
                Tipo de interpretacao
                <select name={`${flow}_${row.id}_field_type`} defaultValue={row.fieldType}>
                  {fieldTypes.map(([value, label]) => <option value={value} key={value}>{label}</option>)}
                </select>
              </label>
            </div>

            <div className="field-grid three">
              <label>
                Pergunta PT-BR
                <input name={`${flow}_${row.id}_question_pt_br`} defaultValue={row.questionPtBr} required />
              </label>
              <label>
                Pergunta PT-PT
                <input name={`${flow}_${row.id}_question_pt_pt`} defaultValue={row.questionPtPt} />
              </label>
              <label>
                Pergunta EN
                <input name={`${flow}_${row.id}_question_en_us`} defaultValue={row.questionEnUs} />
              </label>
            </div>

            <label className="checkbox-label">
              <input name={`${flow}_${row.id}_required`} type="checkbox" defaultChecked={row.required} />
              Obrigatorio
            </label>
          </div>
        ))}
      </div>
    </section>
  );
}
