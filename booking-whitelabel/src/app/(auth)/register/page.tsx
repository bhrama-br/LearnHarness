import Link from "next/link";
import { registerAction } from "@/lib/actions";

function errorMessage(error?: string) {
  if (error === "exists") {
    return "Ja existe uma conta com esse email.";
  }
  if (error === "invalid") {
    return "Preencha nome, email e uma senha com pelo menos 6 caracteres.";
  }
  return null;
}

export default async function RegisterPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const params = await searchParams;
  const error = errorMessage(params.error);

  return (
    <main className="auth-shell">
      <section className="auth-copy">
        <div>
          <p className="eyebrow">Novo operador</p>
          <h1>Crie o painel do agente.</h1>
        </div>
        <p>
          O white-label guarda somente a configuracao do atendimento. As reservas continuam no sistema do cliente, via endpoints.
        </p>
      </section>

      <section className="card">
        <p className="eyebrow">Registro</p>
        <h2>Criar conta</h2>
        {error ? <p className="error">{error}</p> : null}
        <form action={registerAction}>
          <label>
            Nome
            <input name="name" autoComplete="name" required />
          </label>
          <label>
            Email
            <input name="email" type="email" autoComplete="email" required />
          </label>
          <label>
            Senha
            <input name="password" type="password" autoComplete="new-password" minLength={6} required />
          </label>
          <button type="submit">Criar conta</button>
        </form>
        <p className="helper">Ja tem conta? <Link href="/login">Entrar</Link></p>
      </section>
    </main>
  );
}
