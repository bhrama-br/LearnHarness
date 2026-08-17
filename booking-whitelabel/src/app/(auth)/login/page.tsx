import Link from "next/link";
import { loginAction } from "@/lib/actions";

export default async function LoginPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const params = await searchParams;

  return (
    <main className="auth-shell">
      <section className="auth-copy">
        <div>
          <p className="eyebrow">Booking Whitelabel</p>
          <h1>Central de agentes de reserva.</h1>
        </div>
        <p>
          Configure perguntas, mensagens e endpoints externos para que o atendimento por voz reserve sem acessar diretamente o banco do cliente.
        </p>
      </section>

      <section className="card">
        <p className="eyebrow">Entrar</p>
        <h2>Acesse o painel</h2>
        {params.error ? <p className="error">Email ou senha invalidos.</p> : null}
        <form action={loginAction}>
          <label>
            Email
            <input name="email" type="email" autoComplete="email" required />
          </label>
          <label>
            Senha
            <input name="password" type="password" autoComplete="current-password" required />
          </label>
          <button type="submit">Entrar</button>
        </form>
        <p className="helper">Ainda nao tem conta? <Link href="/register">Criar registro</Link></p>
      </section>
    </main>
  );
}
