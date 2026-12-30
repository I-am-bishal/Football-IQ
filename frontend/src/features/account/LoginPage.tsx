import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { LogIn } from "lucide-react";
import { IS_DEMO } from "@/api/client";
import { login, register, useUser } from "@/api/session";
import { PageHeader } from "@/components/PageHeader";
import { Button, Card, CardBody, EmptyState, Field, TextInput } from "@/design-system";

export default function LoginPage() {
  const user = useUser();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (IS_DEMO) {
    return (
      <>
        <PageHeader title="Sign in" />
        <Card><EmptyState icon={<LogIn className="h-5 w-5" aria-hidden />} title="Accounts need the backend" description="This is the browser-only demo, which has no accounts. Run the API and set VITE_API_MODE=live (see docs/DEPLOYMENT.md)." /></Card>
      </>
    );
  }
  if (user) return <Navigate to="/watchlists" replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (mode === "login") await login(email.trim(), password);
      else await register(email.trim(), password, name.trim());
      navigate("/watchlists");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader title={mode === "login" ? "Sign in" : "Create account"} description="An account lets you keep watchlists of players you are tracking." />
      <Card className="max-w-md">
        <CardBody>
          <form onSubmit={submit} className="space-y-4">
            {mode === "register" && (
              <Field label="Display name"><TextInput value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} autoComplete="name" /></Field>
            )}
            <Field label="Email"><TextInput type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" /></Field>
            <Field label="Password"><TextInput type="password" value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete={mode === "login" ? "current-password" : "new-password"} /></Field>
            {error && <p role="alert" className="text-sm text-down">{error}</p>}
            <div className="flex items-center gap-3">
              <Button type="submit" loading={busy}>{mode === "login" ? "Sign in" : "Create account"}</Button>
              <Button type="button" variant="ghost" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(null); }}>
                {mode === "login" ? "Need an account?" : "I have an account"}
              </Button>
            </div>
          </form>
        </CardBody>
      </Card>
    </>
  );
}
