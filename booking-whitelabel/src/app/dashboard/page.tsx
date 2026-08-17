import { logoutAction, saveAgentAction } from "@/lib/actions";
import { requireUser } from "@/lib/auth";
import { getAgentConfigForUser } from "@/lib/db";
import { FieldEditor } from "./field-editor";
import { MessageEditor } from "./message-editor";

export default async function DashboardPage({ searchParams }: { searchParams: Promise<{ saved?: string }> }) {
  const user = await requireUser();
  const params = await searchParams;
  const config = getAgentConfigForUser(user.id);
  const agent = config?.agent;
  const endpoints = config?.endpoints;
  const apiPath = agent ? `/api/agents/${agent.id}/config` : "Salve o agente para gerar a URL";

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Painel admin</p>
          <h2>Configurar agente de reservas</h2>
          <p className="helper">Logado como {user.name} · {user.email}</p>
        </div>
        <form action={logoutAction}>
          <button className="secondary-button" type="submit">Sair</button>
        </form>
      </header>

      {params.saved ? <p className="success">Configuracao salva.</p> : null}

      <section className="dashboard-grid">
        <aside className="panel">
          <p className="eyebrow">Contrato</p>
          <h3>URL do Harness</h3>
          <p className="helper">O servidor Python pode buscar a configuracao do agente por esta rota.</p>
          <pre className="code-box">{apiPath}</pre>

          <div className="stat-list">
            <div className="stat">
              <strong>Cliente exemplo</strong>
              <p className="helper">Use o `restaurant-booking` rodando na porta 3000 para testar.</p>
            </div>
            <div className="stat">
              <strong>Nicho controlado</strong>
              <p className="helper">O agente continua focado em reserva: consultar, marcar, cancelar e encerrar.</p>
            </div>
          </div>
        </aside>

        <section className="panel">
          <form action={saveAgentAction}>
            <div>
              <p className="eyebrow">Identidade</p>
              <h3>Negocio e fala inicial</h3>
            </div>

            <div className="field-grid">
              <label>
                Nome do agente
                <input name="name" defaultValue={agent?.name ?? "Atendente Restaurante Demo"} required />
              </label>
              <label>
                Nome do negocio
                <input name="business_name" defaultValue={agent?.business_name ?? "Restaurante Demo"} required />
              </label>
              <label>
                Nicho
                <select name="niche" defaultValue={agent?.niche ?? "restaurant"}>
                  <option value="restaurant">Restaurante</option>
                  <option value="clinic">Clinica</option>
                  <option value="barbershop">Barbearia</option>
                  <option value="salon">Salao</option>
                  <option value="generic_booking">Reserva generica</option>
                </select>
              </label>
              <label>
                O que sera reservado
                <input name="reservation_subject" defaultValue={agent?.reservation_subject ?? "mesa"} required />
              </label>
              <label>
                Idioma
                <select name="language" defaultValue={agent?.language ?? "pt_br"}>
                  <option value="pt_br">Portugues do Brasil</option>
                  <option value="pt_pt">Portugues de Portugal</option>
                  <option value="en_us">Ingles americano</option>
                </select>
              </label>
            </div>

            <MessageEditor agent={agent} />

            <div>
              <p className="eyebrow">Fluxos do Harness</p>
              <h3>Campos e perguntas configuraveis</h3>
            </div>

            <FieldEditor
              flow="booking"
              title="Agendar"
              description="Configure todos os campos que o endpoint de criacao espera receber e as perguntas em cada idioma."
              fields={config?.fields ?? []}
            />

            <FieldEditor
              flow="cancel"
              title="Cancelar"
              description="Configure os campos que o endpoint de cancelamento espera receber, como codigo da reserva, email, data ou horario."
              fields={config?.fields ?? []}
            />

            <div>
              <p className="eyebrow">Endpoints do cliente</p>
              <h3>Reservas fora do white-label</h3>
            </div>

            <label>
              Consultar disponibilidade
              <input name="availability_url" defaultValue={endpoints?.availability_url ?? "http://localhost:3000/api/availability"} required />
            </label>

            <div className="field-grid">
              <label>
                Parametro de data na disponibilidade
                <input name="availability_date_param" defaultValue={endpoints?.availability_date_param ?? "date"} required />
              </label>
              <label>
                Parametro de quantidade na disponibilidade
                <input name="availability_party_size_param" defaultValue={endpoints?.availability_party_size_param ?? "partySize"} required />
              </label>
            </div>

            <label>
              Criar reserva
              <input name="create_reservation_url" defaultValue={endpoints?.create_reservation_url ?? "http://localhost:3000/api/reservations"} required />
            </label>
            <label>
              Cancelar reserva
              <input name="cancel_reservation_url" defaultValue={endpoints?.cancel_reservation_url ?? "http://localhost:3000/api/reservations/cancel"} required />
            </label>

            <div className="field-grid">
              <label>
                Header de autenticacao
                <input name="auth_header_name" placeholder="Authorization" defaultValue={endpoints?.auth_header_name ?? ""} />
              </label>
              <label>
                Valor do header
                <input name="auth_header_value" placeholder="Bearer ..." defaultValue={endpoints?.auth_header_value ?? ""} />
              </label>
            </div>

            <button type="submit">Salvar configuracao</button>
          </form>
        </section>
      </section>
    </main>
  );
}
