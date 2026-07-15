import { useEffect, useState } from "react";
import { apiRequest } from "./shared/api/client";

function useSubmitState(initialValues) {
  const [values, setValues] = useState(initialValues);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const bind = (field) => ({
    value: values[field],
    onChange: (event) => setValues((prev) => ({ ...prev, [field]: event.target.value }))
  });

  return { values, setValues, loading, setLoading, result, setResult, error, setError, bind };
}

function SectionTitle({ title, subtitle }) {
  return (
    <div className="section-title">
      <h2>{title}</h2>
      {subtitle ? <p>{subtitle}</p> : null}
    </div>
  );
}

function Field({ label, children }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}

function Result({ value, error }) {
  if (error) {
    return <p className="error">{error}</p>;
  }
  if (!value) {
    return null;
  }
  return <pre className="result-box">{JSON.stringify(value, null, 2)}</pre>;
}

export default function App() {
  const [apiBaseUrl, setApiBaseUrl] = useState(import.meta.env.VITE_API_BASE_URL || "http://localhost:8003");
  const [authToken, setAuthToken] = useState(localStorage.getItem("esocial_access_token") || "");
  const [currentUser, setCurrentUser] = useState(null);
  const [users, setUsers] = useState([]);
  const [pendingFirstAccess, setPendingFirstAccess] = useState([]);
  const [module1Status, setModule1Status] = useState(null);
  const [module1Certificates, setModule1Certificates] = useState([]);
  const [authError, setAuthError] = useState("");
  const [activePublicTab, setActivePublicTab] = useState("login");

  const firstAccess = useSubmitState({
    cnpj: "",
    company_name: "",
    responsible_name: "",
    cpf: "",
    corporate_email: ""
  });

  const activation = useSubmitState({ token_plain: "", password: "" });
  const login = useSubmitState({ corporate_email: "", password: "" });
  const forgotPassword = useSubmitState({ corporate_email: "" });
  const resetPassword = useSubmitState({ token_plain: "", new_password: "" });

  const invite = useSubmitState({
    corporate_email: "",
    full_name: "",
    role: "USER"
  });

  const module1Access = useSubmitState({
    certificate_thumbprint: "",
    procuration_cnpj: ""
  });

  const [approvalLoading, setApprovalLoading] = useState(false);
  const [approvalResult, setApprovalResult] = useState(null);
  const [approvalError, setApprovalError] = useState("");

  async function refreshSession(tokenValue = authToken) {
    if (!tokenValue) {
      setCurrentUser(null);
      setUsers([]);
      setPendingFirstAccess([]);
      setModule1Status(null);
      setModule1Certificates([]);
      return;
    }

    const me = await apiRequest("/api/auth/me", {
      method: "GET",
      baseUrl: apiBaseUrl,
      token: tokenValue
    });

    const tenantUsers = await apiRequest("/api/auth/tenant-users", {
      method: "GET",
      baseUrl: apiBaseUrl,
      token: tokenValue
    });

    let pending = [];
    if (String(me.role || "").toUpperCase() === "ADMIN") {
      const pendingResponse = await apiRequest("/api/auth/primeiro-acesso/pendentes", {
        method: "GET",
        baseUrl: apiBaseUrl,
        token: tokenValue
      });
      pending = pendingResponse.items || [];
    }

    let status = null;
    try {
      status = await apiRequest("/api/modulo1/status", {
        method: "GET",
        baseUrl: apiBaseUrl,
        token: tokenValue
      });
    } catch {
      status = null;
    }

    let certs = [];
    try {
      const certResponse = await apiRequest("/api/modulo1/certificados", {
        method: "GET",
        baseUrl: apiBaseUrl,
        token: tokenValue
      });
      certs = certResponse.items || [];
    } catch {
      certs = [];
    }

    setCurrentUser(me);
    setUsers(tenantUsers.items || []);
    setPendingFirstAccess(pending);
    setModule1Status(status);
    setModule1Certificates(certs);
    setAuthError("");
  }

  useEffect(() => {
    if (!authToken) {
      setCurrentUser(null);
      setUsers([]);
      return;
    }

    let cancelled = false;

    async function loadSession() {
      try {
        if (!cancelled) {
          await refreshSession(authToken);
        }
      } catch (err) {
        if (!cancelled) {
          setCurrentUser(null);
          setUsers([]);
          setAuthToken("");
          localStorage.removeItem("esocial_access_token");
          setAuthError(err.message || "Sessao invalida");
        }
      }
    }

    loadSession();
    return () => {
      cancelled = true;
    };
  }, [authToken, apiBaseUrl]);

  async function submitFirstAccess(event) {
    event.preventDefault();
    firstAccess.setLoading(true);
    firstAccess.setError("");
    firstAccess.setResult(null);
    try {
      const data = await apiRequest("/api/auth/primeiro-acesso", {
        method: "POST",
        body: JSON.stringify(firstAccess.values),
        baseUrl: apiBaseUrl
      });
      firstAccess.setResult(data);
      setActivePublicTab("activate");
    } catch (err) {
      firstAccess.setError(err.message);
    } finally {
      firstAccess.setLoading(false);
    }
  }

  async function submitActivation(event) {
    event.preventDefault();
    activation.setLoading(true);
    activation.setError("");
    activation.setResult(null);
    try {
      const data = await apiRequest("/api/auth/ativar-conta", {
        method: "POST",
        body: JSON.stringify(activation.values),
        baseUrl: apiBaseUrl
      });
      activation.setResult(data);
      if (data?.corporate_email) {
        login.setValues((prev) => ({ ...prev, corporate_email: data.corporate_email }));
      }
      setActivePublicTab("login");
    } catch (err) {
      activation.setError(err.message);
    } finally {
      activation.setLoading(false);
    }
  }

  async function submitLogin(event) {
    event.preventDefault();
    login.setLoading(true);
    login.setError("");
    login.setResult(null);
    try {
      const data = await apiRequest("/api/auth/login", {
        method: "POST",
        body: JSON.stringify(login.values),
        baseUrl: apiBaseUrl
      });
      login.setResult(data);
      setAuthToken(data.access_token);
      localStorage.setItem("esocial_access_token", data.access_token);
      await refreshSession(data.access_token);
      setAuthError("");
    } catch (err) {
      login.setError(err.message);
    } finally {
      login.setLoading(false);
    }
  }

  async function submitForgotPassword(event) {
    event.preventDefault();
    forgotPassword.setLoading(true);
    forgotPassword.setError("");
    forgotPassword.setResult(null);
    try {
      const data = await apiRequest("/api/auth/esqueci-senha", {
        method: "POST",
        body: JSON.stringify(forgotPassword.values),
        baseUrl: apiBaseUrl
      });
      forgotPassword.setResult(data);
      if (data?.debug_token) {
        resetPassword.setValues((prev) => ({ ...prev, token_plain: data.debug_token }));
      }
    } catch (err) {
      forgotPassword.setError(err.message);
    } finally {
      forgotPassword.setLoading(false);
    }
  }

  async function submitResetPassword(event) {
    event.preventDefault();
    resetPassword.setLoading(true);
    resetPassword.setError("");
    resetPassword.setResult(null);
    try {
      const data = await apiRequest("/api/auth/redefinir-senha", {
        method: "POST",
        body: JSON.stringify(resetPassword.values),
        baseUrl: apiBaseUrl
      });
      resetPassword.setResult(data);
      if (data?.corporate_email) {
        login.setValues((prev) => ({ ...prev, corporate_email: data.corporate_email }));
      }
      if (login.values.password) {
        login.setValues((prev) => ({ ...prev, password: "" }));
      }
      setActivePublicTab("login");
    } catch (err) {
      resetPassword.setError(err.message);
    } finally {
      resetPassword.setLoading(false);
    }
  }

  async function submitInvite(event) {
    event.preventDefault();
    if (!currentUser) {
      invite.setError("Faca login para convidar usuarios.");
      return;
    }

    invite.setLoading(true);
    invite.setError("");
    invite.setResult(null);
    try {
      const data = await apiRequest("/api/convites", {
        method: "POST",
        body: JSON.stringify({ ...invite.values, admin_user_id: currentUser.user_id }),
        baseUrl: apiBaseUrl
      });
      invite.setResult(data);

      await refreshSession(authToken);
    } catch (err) {
      invite.setError(err.message);
    } finally {
      invite.setLoading(false);
    }
  }

  function logout() {
    setAuthToken("");
    setCurrentUser(null);
    setUsers([]);
    localStorage.removeItem("esocial_access_token");
  }

  async function approvePendingFirstAccess(requestId) {
    setApprovalLoading(true);
    setApprovalError("");
    setApprovalResult(null);
    try {
      const data = await apiRequest(`/api/auth/primeiro-acesso/${requestId}/aprovar`, {
        method: "POST",
        baseUrl: apiBaseUrl,
        token: authToken
      });
      setApprovalResult(data);
      if (data?.debug_token) {
        activation.setValues((prev) => ({ ...prev, token_plain: data.debug_token }));
      }
      await refreshSession(authToken);
    } catch (err) {
      setApprovalError(err.message);
    } finally {
      setApprovalLoading(false);
    }
  }

  async function submitModule1Validation(event) {
    event.preventDefault();
    module1Access.setLoading(true);
    module1Access.setError("");
    module1Access.setResult(null);
    try {
      const data = await apiRequest("/api/modulo1/validar-acesso", {
        method: "POST",
        body: JSON.stringify(module1Access.values),
        baseUrl: apiBaseUrl,
        token: authToken
      });
      module1Access.setResult(data);
    } catch (err) {
      module1Access.setError(err.message);
    } finally {
      module1Access.setLoading(false);
    }
  }

  return (
    <main className="prod-page">
      <header className="prod-header">
        <div>
          <h1>Portal eSocial</h1>
          <p>Ambiente operacional para acesso, administracao de usuarios e evolucao por modulos.</p>
        </div>
        <div className="prod-header-controls">
          <label>API Base URL</label>
          <input value={apiBaseUrl} onChange={(e) => setApiBaseUrl(e.target.value)} />
          {currentUser ? (
            <div className="session-pill">
              <strong>{currentUser.full_name}</strong>
              <span>{currentUser.corporate_email}</span>
              <button type="button" onClick={logout}>Sair</button>
            </div>
          ) : (
            <div className="session-pill muted">Sem sessao autenticada</div>
          )}
          {authError ? <p className="error">{authError}</p> : null}
        </div>
      </header>

      {!currentUser ? (
        <section className="access-area">
          <nav className="tab-row" aria-label="Acesso">
            <button className={activePublicTab === "login" ? "tab active" : "tab"} onClick={() => setActivePublicTab("login")} type="button">Login</button>
            <button className={activePublicTab === "recover" ? "tab active" : "tab"} onClick={() => setActivePublicTab("recover")} type="button">Recuperar Senha</button>
            <button className={activePublicTab === "activate" ? "tab active" : "tab"} onClick={() => setActivePublicTab("activate")} type="button">Ativar Conta</button>
            <button className={activePublicTab === "first" ? "tab active" : "tab"} onClick={() => setActivePublicTab("first")} type="button">Primeiro Acesso</button>
          </nav>

          {activePublicTab === "login" ? (
            <article className="panel">
              <SectionTitle title="Entrar" subtitle="Acesse com email corporativo e senha." />
              <form className="form" onSubmit={submitLogin}>
                <Field label="Email corporativo">
                  <input type="email" placeholder="email@empresa.com.br" {...login.bind("corporate_email")} required />
                </Field>
                <Field label="Senha">
                  <input type="password" placeholder="Senha" {...login.bind("password")} required />
                </Field>
                <button className="primary" disabled={login.loading}>{login.loading ? "Entrando..." : "Entrar"}</button>
              </form>
              <Result value={login.result} error={login.error} />
            </article>
          ) : null}

          {activePublicTab === "recover" ? (
            <article className="panel">
              <SectionTitle title="Recuperar Senha" subtitle="Solicite um token e redefina sua senha sem abrir novo primeiro acesso." />
              <div className="split-forms">
                <form className="form" onSubmit={submitForgotPassword}>
                  <Field label="Email corporativo">
                    <input type="email" placeholder="email@empresa.com.br" {...forgotPassword.bind("corporate_email")} required />
                  </Field>
                  <button className="primary" disabled={forgotPassword.loading}>{forgotPassword.loading ? "Solicitando..." : "Solicitar Token"}</button>
                </form>

                <form className="form" onSubmit={submitResetPassword}>
                  <Field label="Token de redefinicao">
                    <input placeholder="Token" {...resetPassword.bind("token_plain")} required />
                  </Field>
                  <Field label="Nova senha">
                    <input type="password" placeholder="Minimo 8 caracteres" {...resetPassword.bind("new_password")} required />
                  </Field>
                  <button className="primary" disabled={resetPassword.loading}>{resetPassword.loading ? "Redefinindo..." : "Redefinir Senha"}</button>
                </form>
              </div>
              <Result value={forgotPassword.result} error={forgotPassword.error} />
              <Result value={resetPassword.result} error={resetPassword.error} />
            </article>
          ) : null}

          {activePublicTab === "activate" ? (
            <article className="panel">
              <SectionTitle title="Ativar Conta" subtitle="Use o token recebido na aprovacao para cadastrar sua senha." />
              <form className="form" onSubmit={submitActivation}>
                <Field label="Token de ativacao">
                  <input placeholder="Token" {...activation.bind("token_plain")} required />
                </Field>
                <Field label="Senha">
                  <input type="password" placeholder="Minimo 8 caracteres" {...activation.bind("password")} required />
                </Field>
                <button className="primary" disabled={activation.loading}>{activation.loading ? "Ativando..." : "Ativar"}</button>
              </form>
              <Result value={activation.result} error={activation.error} />
            </article>
          ) : null}

          {activePublicTab === "first" ? (
            <article className="panel">
              <SectionTitle title="Solicitar Primeiro Acesso" subtitle="Pre-cadastro para analise e aprovacao inicial." />
              <form className="form" onSubmit={submitFirstAccess}>
                <Field label="CNPJ">
                  <input placeholder="Somente numeros" {...firstAccess.bind("cnpj")} required />
                </Field>
                <Field label="Empresa">
                  <input placeholder="Razao social" {...firstAccess.bind("company_name")} required />
                </Field>
                <Field label="Responsavel">
                  <input placeholder="Nome completo" {...firstAccess.bind("responsible_name")} required />
                </Field>
                <Field label="CPF">
                  <input placeholder="Somente numeros" {...firstAccess.bind("cpf")} required />
                </Field>
                <Field label="Email corporativo">
                  <input type="email" placeholder="email@empresa.com.br" {...firstAccess.bind("corporate_email")} required />
                </Field>
                <button className="primary" disabled={firstAccess.loading}>{firstAccess.loading ? "Enviando..." : "Enviar Solicitacao"}</button>
              </form>
              <Result value={firstAccess.result} error={firstAccess.error} />
            </article>
          ) : null}
        </section>
      ) : (
        <section className="dashboard">
          <article className="panel panel-wide">
            <SectionTitle title="Painel Administrativo" subtitle={`Tenant ${currentUser.tenant_id} | Perfil ${currentUser.role}`} />
            <div className="kpi-row">
              <div className="kpi-card">
                <strong>{users.length}</strong>
                <span>Usuarios no tenant</span>
              </div>
              <div className="kpi-card">
                <strong>Modulo 1</strong>
                <span>{module1Status?.status || "Pronto para configurar"}</span>
              </div>
              <div className="kpi-card">
                <strong>Modulo 2</strong>
                <span>Rubricas / Totalizadores</span>
              </div>
            </div>
          </article>

          <article className="panel">
            <SectionTitle title="Modulo 1 - Certificado e Procuracoes" subtitle="Fluxo direto: escolher certificado digital e selecionar procuracao por CNPJ." />
            <form className="form" onSubmit={submitModule1Validation}>
              <Field label="1) Certificado digital escolhido">
                <select {...module1Access.bind("certificate_thumbprint")} required>
                  <option value="">Selecione um certificado</option>
                  {module1Certificates.map((cert) => (
                    <option key={cert.thumbprint} value={cert.thumbprint}>
                      {`${cert.subject} | ${cert.thumbprint.slice(0, 12)}...`}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="2) CNPJ da procuracao selecionada">
                <input placeholder="Somente numeros" {...module1Access.bind("procuration_cnpj")} required />
              </Field>
              <button className="primary" disabled={module1Access.loading}>
                {module1Access.loading ? "Validando..." : "Validar Acesso do Modulo 1"}
              </button>
            </form>
            <Result value={module1Access.result || module1Status} error={module1Access.error} />
          </article>

          <article className="panel">
            <SectionTitle title="Convidar Usuario" subtitle="Novo usuario herdara automaticamente o tenant atual." />
            <form className="form" onSubmit={submitInvite}>
              <Field label="Email corporativo">
                <input type="email" placeholder="novo.usuario@empresa.com.br" {...invite.bind("corporate_email")} required />
              </Field>
              <Field label="Nome completo">
                <input placeholder="Nome do colaborador" {...invite.bind("full_name")} required />
              </Field>
              <Field label="Perfil">
                <select {...invite.bind("role")}>
                  <option value="USER">USER</option>
                  <option value="ADMIN">ADMIN</option>
                </select>
              </Field>
              <button className="primary" disabled={invite.loading}>{invite.loading ? "Convidando..." : "Enviar Convite"}</button>
            </form>
            <Result value={invite.result} error={invite.error} />
          </article>

          <article className="panel">
            <SectionTitle title="Usuarios do Tenant" subtitle="Controle de acessos ativos no ambiente da empresa." />
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Nome</th>
                    <th>Email</th>
                    <th>Perfil</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {users.length === 0 ? (
                    <tr>
                      <td colSpan="4">Nenhum usuario encontrado.</td>
                    </tr>
                  ) : users.map((user) => (
                    <tr key={user.user_id}>
                      <td>{user.full_name}</td>
                      <td>{user.corporate_email}</td>
                      <td>{user.role}</td>
                      <td>{user.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </article>

          {String(currentUser.role || "").toUpperCase() === "ADMIN" ? (
            <article className="panel panel-wide">
              <SectionTitle title="Aprovacoes de Primeiro Acesso" subtitle="Fila operacional para aprovar solicitacoes pendentes sem usar laboratorio tecnico." />
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Empresa</th>
                      <th>CNPJ</th>
                      <th>Responsavel</th>
                      <th>Email</th>
                      <th>Acao</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pendingFirstAccess.length === 0 ? (
                      <tr>
                        <td colSpan="6">Sem solicitacoes pendentes.</td>
                      </tr>
                    ) : pendingFirstAccess.map((item) => (
                      <tr key={item.request_id}>
                        <td>{item.request_id}</td>
                        <td>{item.company_name}</td>
                        <td>{item.cnpj}</td>
                        <td>{item.responsible_name}</td>
                        <td>{item.corporate_email}</td>
                        <td>
                          <button
                            type="button"
                            className="action-link"
                            disabled={approvalLoading}
                            onClick={() => approvePendingFirstAccess(item.request_id)}
                          >
                            {approvalLoading ? "Aprovando..." : "Aprovar"}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Result value={approvalResult} error={approvalError} />
            </article>
          ) : null}
        </section>
      )}
    </main>
  );
}
