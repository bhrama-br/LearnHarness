import type { Agent } from "@/lib/db";

const languages = [
  ["pt_br", "PT-BR"],
  ["pt_pt", "PT-PT"],
  ["en_us", "EN"],
] as const;

const defaultMessages: Record<string, string> = {
  initial_message: "Ola. Posso marcar ou cancelar uma reserva. O que deseja fazer?",
  confirmation_message: "Reserva confirmada para {date} as {time}.",
  end_call_message: "Vou desligar. Caso queira fazer a reserva, ligue novamente.",
  ask_time_message: "Tenho estes horarios disponiveis: {times}. Qual prefere?",
  no_slots_message: "Nao encontrei horarios disponiveis para essa data. Quer tentar outra data?",
  cancel_missing_message: "Para desmarcar, preciso dos dados de cancelamento configurados.",
  cancel_success_message: "Reserva desmarcada com sucesso.",
  repeat_code_message: "Claro. O numero da sua reserva e {code}.",
  no_code_to_repeat_message: "Ainda nao tenho um numero de reserva para repetir nesta chamada.",
  error_message: "{message}",
};

const messageRows = [
  ["initial_message", "Mensagem inicial"],
  ["confirmation_message", "Reserva criada"],
  ["end_call_message", "Encerrar ligacao"],
  ["ask_time_message", "Perguntar horario"],
  ["no_slots_message", "Sem disponibilidade"],
  ["cancel_missing_message", "Cancelar sem dados"],
  ["cancel_success_message", "Cancelamento feito"],
  ["repeat_code_message", "Repetir codigo"],
  ["no_code_to_repeat_message", "Sem codigo para repetir"],
  ["error_message", "Erro do endpoint"],
] as const;

function messageValue(agent: Agent | undefined, messageKey: string, language: string) {
  const value = agent?.[`${messageKey}_${language}` as keyof Agent];
  return typeof value === "string" && value ? value : defaultMessages[messageKey];
}

export function MessageEditor({ agent }: { agent?: Agent }) {
  return (
    <div className="flow-box">
      <div className="flow-box-header">
        <div>
          <h4>Falas do Harness</h4>
          <p className="helper">Configure os textos operacionais em PT-BR, PT-PT e EN. Use {"{times}"}, {"{date}"}, {"{time}"}, {"{party}"}, {"{code}"} e {"{message}"} quando precisar.</p>
        </div>
      </div>

      <div className="dynamic-fields">
        {messageRows.map(([messageKey, label]) => (
          <div className="dynamic-field" key={messageKey}>
            <strong>{label}</strong>
            <div className="field-grid three">
              {languages.map(([language, languageLabel]) => (
                <label key={`${messageKey}_${language}`}>
                  {languageLabel}
                  <textarea name={`${messageKey}_${language}`} defaultValue={messageValue(agent, messageKey, language)} />
                </label>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
