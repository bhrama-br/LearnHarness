# Booking Whitelabel

Painel white-label para configurar agentes telefonicos de reserva.

## Rodar

```bash
cd booking-whitelabel
npm install
npm run dev
```

O app roda em:

```text
http://localhost:3001
```

## Fluxo

1. Crie uma conta em `/register`.
2. Entre no painel em `/login`.
3. Configure o agente em `/dashboard`.
4. Use os endpoints do projeto `restaurant-booking` como cliente exemplo:

```text
GET  http://localhost:3000/api/availability
POST http://localhost:3000/api/reservations
POST http://localhost:3000/api/reservations/cancel
```

## API Para O Harness

Depois de salvar o agente, use:

```text
GET /api/agents/:id/config
```

Essa rota retorna a identidade do agente, perguntas configuradas e endpoints externos que o servidor Python podera chamar.
