# Booking Whitelabel Plan

## Objetivo

Criar um novo projeto white-label para configurar agentes telefonicos de reserva. O projeto `restaurant-booking` continua sendo apenas um cliente exemplo, com endpoints reais para consultar disponibilidade, criar reserva e cancelar reserva.

O novo projeto sera `booking-whitelabel`, construido com Next.js, Node.js e SQLite.

## Escopo Do MVP

- Registro de usuario.
- Login de usuario.
- Sessao simples via cookie HTTP-only.
- Dashboard admin protegido.
- Configuracao de um agente de reservas por usuario.
- Configuracao dos endpoints externos usados pelo agente.
- API para o servidor Python/Harness buscar a configuracao do agente.
- Editor dinamico de campos para os fluxos Agendar e Cancelar.
- Perguntas e falas operacionais em PT-BR, PT-PT e EN.
- Nomes dos campos esperados pelos endpoints configuraveis pelo admin.

## Fora Do Escopo Inicial

- Multi-tenant avancado por dominio ou numero telefonico.
- Billing/assinaturas.
- Editor visual complexo de fluxo conversacional.
- Execucao do atendimento telefonico dentro do Next.js.
- Integracao direta com banco de dados dos clientes.

## Arquitetura

```text
restaurant-booking/
  Cliente exemplo.
  Expoe endpoints de disponibilidade, reserva e cancelamento.

booking-whitelabel/
  Novo painel white-label.
  Guarda configuracao do agente e endpoints externos.

server.py
  Futuramente carrega configuracao do booking-whitelabel.
  Durante a chamada, pergunta os campos configurados e chama endpoints externos.
```

## Fluxo Do Usuario Admin

1. Usuario acessa `/register`.
2. Cria conta com nome, email e senha.
3. Faz login em `/login`.
4. Entra no dashboard.
5. Configura:
   - nome do agente;
   - nome do negocio;
   - nicho;
   - o que sera reservado;
   - idioma;
   - mensagem inicial;
   - mensagem de confirmacao;
   - mensagem de encerramento;
  - falas operacionais do Harness em PT-BR, PT-PT e EN;
  - perguntas/campos obrigatorios para Agendar;
  - perguntas/campos obrigatorios para Cancelar;
  - nome exato do campo que cada endpoint espera receber;
  - tipo de interpretacao do campo, como texto, nome, telefone, email, quantidade, data, horario ou codigo da reserva;
   - URLs dos endpoints externos.
6. Salva a configuracao.
7. O servidor Python pode buscar a configuracao por API.

## Endpoints Do Cliente Exemplo

Para usar o projeto `restaurant-booking` como cliente exemplo:

```text
Disponibilidade:
GET http://localhost:3000/api/availability?date=2026-08-15&partySize=2

Criar reserva:
POST http://localhost:3000/api/reservations

Cancelar reserva:
POST http://localhost:3000/api/reservations/cancel
```

## Modelo De Dados

### users

- id
- name
- email
- password_hash
- created_at

### agents

- id
- user_id
- name
- business_name
- niche
- reservation_subject
- language
- initial_message
- confirmation_message
- end_call_message
- initial_message_pt_br / initial_message_pt_pt / initial_message_en_us
- confirmation_message_pt_br / confirmation_message_pt_pt / confirmation_message_en_us
- end_call_message_pt_br / end_call_message_pt_pt / end_call_message_en_us
- ask_time_message_pt_br / ask_time_message_pt_pt / ask_time_message_en_us
- no_slots_message_pt_br / no_slots_message_pt_pt / no_slots_message_en_us
- cancel_missing_message_pt_br / cancel_missing_message_pt_pt / cancel_missing_message_en_us
- cancel_success_message_pt_br / cancel_success_message_pt_pt / cancel_success_message_en_us
- repeat_code_message_pt_br / repeat_code_message_pt_pt / repeat_code_message_en_us
- no_code_to_repeat_message_pt_br / no_code_to_repeat_message_pt_pt / no_code_to_repeat_message_en_us
- error_message_pt_br / error_message_pt_pt / error_message_en_us
- created_at
- updated_at

### agent_fields

- id
- agent_id
- flow
- field_key
- endpoint_key
- field_type
- label
- question
- question_pt_br
- question_pt_pt
- question_en_us
- required
- sort_order

### agent_endpoints

- id
- agent_id
- availability_url
- availability_date_param
- availability_party_size_param
- create_reservation_url
- cancel_reservation_url
- auth_header_name
- auth_header_value
- created_at
- updated_at

## Contrato Da API De Configuracao

O Python/Harness podera chamar:

```text
GET /api/agents/:id/config
```

Resposta esperada:

```json
{
  "agent": {
    "id": 1,
    "name": "Atendente Restaurante Demo",
    "business_name": "Restaurante Demo",
    "niche": "restaurant",
    "reservation_subject": "mesa",
    "language": "pt_br",
    "initial_message": "Ola. Posso marcar ou cancelar uma reserva. O que deseja fazer?",
    "confirmation_message": "Reserva confirmada para {date} as {time}.",
    "end_call_message": "Vou desligar. Caso queira fazer a reserva, ligue novamente.",
    "initial_message_pt_br": "Ola. Posso marcar ou cancelar uma reserva. O que deseja fazer?",
    "initial_message_pt_pt": "Ola. Posso marcar ou cancelar uma reserva. O que deseja fazer?",
    "initial_message_en_us": "Hello. I can book or cancel a reservation. What would you like to do?",
    "ask_time_message_pt_br": "Tenho estes horarios disponiveis: {times}. Qual prefere?",
    "cancel_success_message_pt_br": "Reserva desmarcada com sucesso."
  },
  "fields": [
    {
      "flow": "booking",
      "field_key": "customer_name",
      "endpoint_key": "customer_name",
      "field_type": "name",
      "label": "Nome",
      "question": "Qual e o nome da reserva?",
      "question_pt_br": "Qual e o nome da reserva?",
      "question_pt_pt": "Qual e o nome da reserva?",
      "question_en_us": "What name should I put on the reservation?",
      "required": true,
      "sort_order": 1
    },
    {
      "flow": "cancel",
      "field_key": "reservation_code",
      "endpoint_key": "reservation_code",
      "field_type": "reservation_code",
      "label": "Codigo da reserva",
      "question_pt_br": "Qual e o codigo da reserva?",
      "question_pt_pt": "Qual e o codigo da reserva?",
      "question_en_us": "What is the reservation code?",
      "required": true,
      "sort_order": 1
    }
  ],
  "endpoints": {
    "availability_url": "http://localhost:3000/api/availability",
    "availability_date_param": "date",
    "availability_party_size_param": "partySize",
    "create_reservation_url": "http://localhost:3000/api/reservations",
    "cancel_reservation_url": "http://localhost:3000/api/reservations/cancel",
    "auth_header_name": "",
    "auth_header_value": ""
  }
}
```

## Implementacao Inicial

1. Criar projeto `booking-whitelabel`.
2. Configurar Next.js App Router com TypeScript.
3. Adicionar SQLite via `better-sqlite3`.
4. Criar camada `src/lib/db.ts` com inicializacao das tabelas.
5. Criar camada `src/lib/auth.ts` com hash de senha, login e cookie de sessao.
6. Criar telas `/register`, `/login` e `/dashboard`.
7. Criar Server Actions para salvar configuracao do agente.
8. Criar API `GET /api/agents/[id]/config`.
9. Validar com `npm run build`.

## Proximo Passo Depois Do MVP

Alterar o `server.py` para carregar um agente configuravel do `booking-whitelabel` e substituir o `RestaurantBookingHarness` por um `ConfigurableBookingHarness`.

Status: implementado. Para iniciar o servidor de voz, informe a URL de configuracao do agente:

```bash
WHITELABEL_AGENT_CONFIG_URL="http://localhost:3001/api/agents/1/config" python3 server.py
```

O acesso direto ao SQLite do restaurante e o `RestaurantBookingHarness` antigo foram removidos. O servidor agora usa somente configuracoes do white-label e endpoints externos do cliente.

Depois que uma reserva e confirmada, o Harness fala a confirmacao, informa o codigo quando disponivel, faz a despedida configurada e fecha a ligacao automaticamente.

## Status Atual Dos Campos Dinamicos

Implementado:

- O dashboard tem dois boxes: Agendar e Cancelar.
- Cada box permite adicionar/remover campos.
- Cada campo define o nome exato enviado ao endpoint (`endpoint_key`).
- Cada campo define o tipo usado pelo Harness para interpretar a fala (`field_type`).
- Cada campo tem pergunta em PT-BR, PT-PT e EN.
- As falas operacionais do Harness tambem sao configuraveis em PT-BR, PT-PT e EN.
- O cancelamento nao usa mais campos hardcoded; ele segue os campos configurados no box Cancelar.
- A disponibilidade usa nomes configuraveis para parametros de data e quantidade.
