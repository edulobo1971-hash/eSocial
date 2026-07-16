import { useCallback, useEffect, useRef, useState } from "react";
import { apiRequest } from "./shared/api/client";

const RUBRICAS_TABELAS_ALVO = ["1", "2", "4", "10", "19", "22", "EA001"];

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

function AccordionPanel({ id, title, subtitle, activePanel, setActivePanel, collapsedLabel, children, panelClassName = "" }) {
  const isOpen = activePanel === id;

  return (
    <article className={`panel accordion-panel ${panelClassName}`.trim()}>
      <button
        type="button"
        className="accordion-header"
        onClick={() => setActivePanel(isOpen ? "" : id)}
        aria-expanded={isOpen}
      >
        <span>
          <strong>{title}</strong>
          {subtitle ? <em>{subtitle}</em> : null}
        </span>
        <span className="accordion-state">{isOpen ? "Recolher" : "Abrir"}</span>
      </button>

      {isOpen ? (
        <div className="accordion-body">{children}</div>
      ) : (
        <p className="accordion-collapsed">{collapsedLabel}</p>
      )}
    </article>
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

function Module1OperationalResult({ value, error, onReloadCertificates, onResetValidation, onFocusCnpj, accessValues }) {
  if (error) {
    return <p className="error">{error}</p>;
  }

  if (!value || typeof value !== "object") {
    return null;
  }

  const status = String(value.status || "SEM_STATUS");
  const message = String(value.message || "Resultado recebido do modulo 1.");
  const checks = value.checks && typeof value.checks === "object" ? Object.entries(value.checks) : [];
  const rememberedSelection = value.remembered_selection && typeof value.remembered_selection === "object"
    ? value.remembered_selection
    : null;
  const certificateThumbprint = String(accessValues?.certificate_thumbprint || rememberedSelection?.certificate_thumbprint || "").trim();
  const procurationCnpj = String(accessValues?.procuration_cnpj || rememberedSelection?.procuration_cnpj || "").trim();
  const hasModeContext = Boolean(certificateThumbprint);
  const usingProcuration = Boolean(procurationCnpj);
  const nextSteps = Array.isArray(value.next_steps) ? value.next_steps : [];
  const allChecksOk = checks.length > 0 && checks.every(([, checkValue]) => Boolean(checkValue));
  const isSuccess = status.toUpperCase().includes("VALIDADO") || allChecksOk;
  const hasOperationalChecks = checks.length > 0;
  const friendlyStatus = isSuccess
    ? "Acesso confirmado"
    : status === "PRONTO_PARA_HOMOLOGACAO"
      ? "Pronto para uso"
      : status === "SEM_STATUS"
        ? "Aguardando validacao"
        : status.replaceAll("_", " ");
  const friendlyCheckLabel = (checkName) => {
    const normalized = String(checkName || "").toLowerCase();
    if (normalized.includes("certificate_selected_ok")) {
      return "Certificado selecionado";
    }
    if (normalized.includes("procuration_cnpj_ok")) {
      return "CNPJ de procuracao informado";
    }
    return String(checkName || "").replaceAll("_", " ");
  };
  const friendlyNextStep = (step) => {
    const normalized = String(step || "").toLowerCase();
    if (normalized.includes("conectar leitura do certificado")) {
      return "Conectar a leitura do certificado no Windows";
    }
    if (normalized.includes("validacao real de escopo da procuracao")) {
      return "Validar o escopo da procuracao no CNPJ informado";
    }
    return String(step || "");
  };

  return (
    <div className={isSuccess ? "module1-result success" : "module1-result warning"}>
      <p className="module1-result-title">
        {isSuccess ? "Ultima validacao executada" : "Estado operacional do modulo"}
      </p>
      <p className="module1-result-hint">
        {hasOperationalChecks
          ? "Este bloco mostra o resultado da ultima validacao feita no botao acima."
          : "Este bloco mostra o estado atual carregado do modulo 1 antes de uma validacao manual."}
      </p>
      {hasModeContext ? (
        <p className={usingProcuration ? "module1-mode-badge procuration" : "module1-mode-badge direct"}>
          {usingProcuration ? "Modo: Com procuracao" : "Modo: Certificado direto da empresa"}
        </p>
      ) : null}
      <p className="module1-result-line"><strong>{isSuccess ? "Resultado" : "Estado"}:</strong> {friendlyStatus}</p>
      <p className="module1-result-line"><strong>Resumo:</strong> {message}</p>
      <details className="module1-technical-details">
        <summary>Ver dado tecnico</summary>
        <p><strong>Status bruto:</strong> {status}</p>
      </details>

      {checks.length > 0 ? (
        <div className="module1-result-block">
          <p className="module1-result-subtitle">Checklist da validacao</p>
          <ul className="module1-result-list">
            {checks.map(([checkName, checkValue]) => (
              <li key={checkName}>
                {Boolean(checkValue) ? "OK" : "PENDENTE"} - {friendlyCheckLabel(checkName)}
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      <div className="module1-result-block">
        <p className="module1-result-subtitle">Acoes guiadas</p>
        <div className="module1-guided-actions">
          <button type="button" className="action-link" onClick={onReloadCertificates} disabled={!onReloadCertificates}>
            Atualizar certificados
          </button>
          <button type="button" className="action-link" onClick={onResetValidation} disabled={!onResetValidation}>
            Nova validacao
          </button>
          <button type="button" className="action-link" onClick={onFocusCnpj} disabled={!onFocusCnpj}>
            Focar CNPJ
          </button>
        </div>
      </div>

      {nextSteps.length > 0 ? (
        <div className="module1-result-block">
          <p className="module1-result-subtitle">Proximos passos</p>
          <ol className="module1-result-list ordered">
            {nextSteps.map((step, index) => (
              <li key={`${index}-${step}`}>{friendlyNextStep(step)}</li>
            ))}
          </ol>
        </div>
      ) : null}
    </div>
  );
}

function Module2ExecutionResult({ value, error, onPrevPartition, onNextPartition, onFirstPartition, onLastPartition, loading }) {
  if (error) {
    return <p className="error">{error}</p>;
  }

  if (!value || typeof value !== "object") {
    return null;
  }

  const status = String(value.status || "SEM_STATUS");
  const message = String(value.message || "Previa de extracao pronta.");
  const storageMode = String(value.storage_mode || "STAGING");
  const stagingId = Number(value.staging_id || 0);
  const nextSteps = Array.isArray(value.next_steps) ? value.next_steps : [];
  const items = Array.isArray(value.items) ? value.items : [];
  const extractedData = Array.isArray(value.extracted_data) ? value.extracted_data : [];
  const extractedCount = Number(value.extracted_count || extractedData.length || 0);
  const totalAvailable = Number(value.total_available || extractedCount || 0);
  const totalPartitions = Number(value.total_partitions || 1);
  const partitionSize = Number(value.partition_size || extractedCount || 1);
  const partitionNumber = Number(value.partition_number || 1);
  const autoBatches = Array.isArray(value.auto_batches) ? value.auto_batches : [];
  const autoCancelled = Boolean(value.auto_cancelled);
  const autoProcessedPartitions = Number(value.auto_processed_partitions || 0);
  const history = Array.isArray(value.history) ? value.history : [];
  const extractionType = String(value.extraction_type || "dados_base");
  const referencePeriod = String(value.reference_period || "sem periodo informado");
  const scope = String(value.scope || "tenant_atual");
  const tabelaRubrica = String(value.tabela_rubrica || "01");
  const rubricasRule = extractionType === "rubricas"
    ? `Tabela ${tabelaRubrica} | Competencia considerada: >= ${referencePeriod}`
    : "";
  const filteredHistory = history.filter(
    (entry) => String(entry?.extraction_type || "") === extractionType
  );

  return (
    <div className="module2-result">
      <p className="module2-result-title">Próxima extração preparada</p>
      <p className="module2-result-line"><strong>Status:</strong> {status.replaceAll("_", " ")}</p>
      <p className="module2-result-line"><strong>Resumo:</strong> {message}</p>
      <p className="module2-result-line"><strong>Armazenamento:</strong> {storageMode}</p>
      {stagingId > 0 ? <p className="module2-result-line"><strong>Staging ID:</strong> {stagingId}</p> : null}
      <p className="module2-result-line"><strong>Registros extraidos:</strong> {extractedCount}</p>
      <p className="module2-result-line"><strong>Total disponivel:</strong> {totalAvailable}</p>
      <p className="module2-result-line"><strong>Particao:</strong> {partitionNumber} de {totalPartitions} | Lote: {partitionSize}</p>
      {autoBatches.length > 0 ? (
        <p className="module2-result-line">
          <strong>Execucao automatica:</strong> {autoProcessedPartitions} particoes processadas{autoCancelled ? " (interrompida)" : ""}
        </p>
      ) : null}
      {rubricasRule ? <p className="module2-result-line"><strong>Regra Rubricas:</strong> {rubricasRule}</p> : null}
      <div className="module2-result-grid">
        <div>
          <strong>Tipo</strong>
          <span>{extractionType.replaceAll("_", " ")}</span>
        </div>
        <div>
          <strong>Período</strong>
          <span>{referencePeriod}</span>
        </div>
        <div>
          <strong>Escopo</strong>
          <span>{scope.replaceAll("_", " ")}</span>
        </div>
        {extractionType === "rubricas" ? (
          <div>
            <strong>Tabela</strong>
            <span>{tabelaRubrica}</span>
          </div>
        ) : null}
      </div>
      {extractionType === "rubricas" ? (
        <div className="module2-rubricas-meta">
          <div className="module2-rubricas-chip">
            <strong>Tabela</strong>
            <span>{tabelaRubrica}</span>
          </div>
          <div className="module2-rubricas-chip">
            <strong>Competência</strong>
            <span>&gt;= {referencePeriod}</span>
          </div>
          <div className="module2-rubricas-chip">
            <strong>Recepção</strong>
            <span>{extractedData[0]?.data_recepcao ? String(extractedData[0].data_recepcao).replace("T", " ") : "Registros do lote"}</span>
          </div>
        </div>
      ) : null}

      <div className="module2-pagination-row">
        <button type="button" className="action-link" onClick={onFirstPartition} disabled={loading || partitionNumber <= 1}>Primeira</button>
        <button type="button" className="action-link" onClick={onPrevPartition} disabled={loading || partitionNumber <= 1}>Anterior</button>
        <span>Pagina {partitionNumber}/{totalPartitions}</span>
        <button type="button" className="action-link" onClick={onNextPartition} disabled={loading || partitionNumber >= totalPartitions}>Proxima</button>
        <button type="button" className="action-link" onClick={onLastPartition} disabled={loading || partitionNumber >= totalPartitions}>Ultima</button>
      </div>

      {items.length > 0 ? (
        <div className="module2-result-block">
          <p className="module2-result-subtitle">Itens preparados</p>
          <div className="module2-item-grid">
            {items.map((item) => (
              <div className="module2-item-card" key={`${item.code}-${item.name}`}>
                <strong>{String(item.code || "ITEM")}</strong>
                <span>{String(item.name || "Sem nome")}</span>
                <small>{String(item.status || "SEM_STATUS")}</small>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {extractedData.length > 0 ? (
        <div className="module2-result-block">
          <p className="module2-result-subtitle">Dados extraidos (staging)</p>
          {extractionType === "rubricas" ? (
            <div className="module2-scroll-grid-wrap">
              <table className="module2-scroll-grid">
                <thead>
                  <tr>
                    <th className="sticky-left">Codigo</th>
                    <th>Tabela</th>
                    <th>Competência</th>
                    <th>Recepção</th>
                    <th>Descricao da Rubrica</th>
                    <th>Natureza da Rubrica</th>
                    <th>Tipo da Rubrica</th>
                    <th>Incidencia CP</th>
                    <th>Incidencia IR</th>
                    <th>Incidencia FGTS</th>
                    <th>Acao</th>
                    <th>Tenant</th>
                    <th>CNPJ FK</th>
                  </tr>
                </thead>
                <tbody>
                  {extractedData.map((entry, index) => (
                    <tr key={`extracted-rubrica-${index}`}>
                      <td className="sticky-left">{String(entry.codigo_rubrica || "-")}</td>
                      <td>{String(entry.tabela_rubrica || "-")}</td>
                      <td>{String(entry.inicio_validade || "-")}</td>
                      <td>{String(entry.data_recepcao || "-")}</td>
                      <td>{String(entry.descricao_rubrica || "-")}</td>
                      <td>{String(entry.natureza_rubrica || "-")}</td>
                      <td>{String(entry.tipo_rubrica || "-")}</td>
                      <td>{String(entry.incidencia_cp || "-")}</td>
                      <td>{String(entry.incidencia_ir || "-")}</td>
                      <td>{String(entry.incidencia_fgts || "-")}</td>
                      <td>{String(entry.acao || "-")}</td>
                      <td>{String(entry.tenant_id || "-")}</td>
                      <td>{String(entry.cnpj_fk || "-")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="module2-history-list">
              {extractedData.map((entry, index) => (
                <div className="module2-history-card" key={`extracted-${index}`}>
                  <strong>Registro {index + 1}</strong>
                  <span>{Object.entries(entry).map(([k, v]) => `${k}: ${String(v)}`).join(" | ")}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="module2-result-block">
          <p className="module2-result-subtitle">Dados extraidos (staging)</p>
          <p className="module2-preview-text">Nenhum dado encontrado na base eSocial para o tipo/período informado.</p>
        </div>
      )}

      {nextSteps.length > 0 ? (
        <div className="module2-result-block">
          <p className="module2-result-subtitle">Próximos passos</p>
          <ol className="module2-result-list">
            {nextSteps.map((step, index) => (
              <li key={`${index}-${step}`}>{step}</li>
            ))}
          </ol>
        </div>
      ) : null}

      {autoBatches.length > 0 ? (
        <div className="module2-result-block">
          <p className="module2-result-subtitle">Resumo por lote</p>
          <div className="module2-scroll-grid-wrap">
            <table className="module2-scroll-grid module2-batch-grid">
              <thead>
                <tr>
                  <th>Particao</th>
                  <th>Registros no lote</th>
                  <th>Total disponivel</th>
                </tr>
              </thead>
              <tbody>
                {autoBatches.map((batch, index) => (
                  <tr key={`batch-${index}`}>
                    <td>{String(batch.partition_number || "-")}</td>
                    <td>{String(batch.extracted_count || 0)}</td>
                    <td>{String(batch.total_available || totalAvailable || 0)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}

      {filteredHistory.length > 0 ? (
        <div className="module2-result-block">
          <p className="module2-result-subtitle">Histórico recente (tipo selecionado)</p>
          <div className="module2-history-list">
            {filteredHistory.map((entry) => (
              <div className="module2-history-card" key={entry.id}>
                <strong>{String(entry.extraction_type || "extracao").replaceAll("_", " ")}</strong>
                <span>{String(entry.reference_period || "sem periodo")}</span>
                <small>{String(entry.status || "SEM_STATUS").replaceAll("_", " ")}</small>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}

function formatCertificateOption(cert) {
  const subject = String(cert?.subject || "");
  const cnMatch = subject.match(/CN=([^,]+)/i);
  const main = cnMatch?.[1] || subject;
  const compact = main.length > 48 ? `${main.slice(0, 48)}...` : main;
  const thumb = String(cert?.thumbprint || "");
  return `${compact} | ${thumb.slice(0, 12)}...`;
}

export default function App() {
  const [apiBaseUrl, setApiBaseUrl] = useState(import.meta.env.VITE_API_BASE_URL || "http://localhost:8003");
  const [authToken, setAuthToken] = useState(localStorage.getItem("esocial_access_token") || "");
  const [currentUser, setCurrentUser] = useState(null);
  const [users, setUsers] = useState([]);
  const [pendingFirstAccess, setPendingFirstAccess] = useState([]);
  const [module1Status, setModule1Status] = useState(null);
  const [module1Certificates, setModule1Certificates] = useState([]);
  const [module1CertLoading, setModule1CertLoading] = useState(false);
  const [module1CertError, setModule1CertError] = useState("");
  const [authError, setAuthError] = useState("");
  const [activePublicTab, setActivePublicTab] = useState("login");
  const [activeDashboardPanel, setActiveDashboardPanel] = useState("module2");
  const [dashboardCardView, setDashboardCardView] = useState("");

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

  const module2Execution = useSubmitState({
    extraction_type: "dados_base",
    reference_period: "",
    scope: "tenant_atual",
    tabela_rubrica: "TODAS",
    partition_size: "500",
    partition_number: "1"
  });
  const [module2Sync, setModule2Sync] = useState({ loading: false, error: "", result: null });
  const [module2AutoProgress, setModule2AutoProgress] = useState({ active: false, current: 0, total: 0 });
  const [module2View, setModule2View] = useState("execute");

  const module1Access = useSubmitState({
    certificate_thumbprint: "",
    procuration_cnpj: ""
  });
  const module1CnpjRef = useRef(null);
  const refreshInFlightRef = useRef(false);
  const lastRefreshAtRef = useRef(0);
  const module2AutoCloseTimerRef = useRef(null);
  const module2AutoCancelRef = useRef(false);

  const module1StorageKey = currentUser?.user_id
    ? `esocial_module1_access_${currentUser.user_id}`
    : "";

  const [approvalLoading, setApprovalLoading] = useState(false);
  const [approvalResult, setApprovalResult] = useState(null);
  const [approvalError, setApprovalError] = useState("");

  const refreshSession = useCallback(async (tokenValue = authToken) => {
    if (!tokenValue) {
      setCurrentUser(null);
      setUsers([]);
      setPendingFirstAccess([]);
      setModule1Status(null);
      setModule1Certificates([]);
      setModule1CertError("");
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

    setModule1CertLoading(true);
    let certs = [];
    let certErr = "";
    try {
      const certResponse = await apiRequest("/api/modulo1/certificados", {
        method: "GET",
        baseUrl: apiBaseUrl,
        token: tokenValue
      });
      certs = certResponse.items || [];
      certErr = "";
    } catch (err) {
      certs = [];
      certErr = err.message || "Falha ao listar certificados";
    } finally {
      setModule1CertLoading(false);
    }

    setCurrentUser(me);
    setUsers(tenantUsers.items || []);
    setPendingFirstAccess(pending);
    setModule1Status(status);
    setModule1Certificates(certs);
    setModule1CertError(certErr);
    setAuthError("");
  }, [authToken, apiBaseUrl]);

  async function reloadModule1Certificates() {
    if (!authToken) {
      return;
    }
    setModule1CertLoading(true);
    setModule1CertError("");
    try {
      const certResponse = await apiRequest("/api/modulo1/certificados", {
        method: "GET",
        baseUrl: apiBaseUrl,
        token: authToken
      });
      setModule1Certificates(certResponse.items || []);
    } catch (err) {
      setModule1CertError(err.message || "Falha ao listar certificados");
      setModule1Certificates([]);
    } finally {
      setModule1CertLoading(false);
    }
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
  }, [authToken, refreshSession]);

  useEffect(() => {
    if (!authToken) {
      return;
    }

    const runRefresh = (force = false) => {
      const now = Date.now();
      if (!force && (refreshInFlightRef.current || now - lastRefreshAtRef.current < 8000)) {
        return;
      }

      refreshInFlightRef.current = true;
      lastRefreshAtRef.current = now;
      refreshSession(authToken)
        .catch(() => {
          // Sessao invalida ja e tratada no fluxo principal de refresh.
        })
        .finally(() => {
          refreshInFlightRef.current = false;
        });
    };

    const intervalId = setInterval(() => runRefresh(false), 30000);

    const onFocus = () => runRefresh(false);
    const onVisibilityChange = () => {
      if (document.visibilityState === "visible") {
        runRefresh(false);
      }
    };

    window.addEventListener("focus", onFocus);
    document.addEventListener("visibilitychange", onVisibilityChange);

    return () => {
      clearInterval(intervalId);
      window.removeEventListener("focus", onFocus);
      document.removeEventListener("visibilitychange", onVisibilityChange);
    };
  }, [authToken, refreshSession]);

  useEffect(() => () => {
    if (module2AutoCloseTimerRef.current) {
      clearTimeout(module2AutoCloseTimerRef.current);
      module2AutoCloseTimerRef.current = null;
    }
  }, []);

  useEffect(() => {
    if (!module1StorageKey) {
      return;
    }

    try {
      const raw = localStorage.getItem(module1StorageKey);
      if (!raw) {
        return;
      }
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object") {
        return;
      }

      module1Access.setValues((prev) => ({
        certificate_thumbprint: prev.certificate_thumbprint || String(parsed.certificate_thumbprint || ""),
        procuration_cnpj: prev.procuration_cnpj || String(parsed.procuration_cnpj || "")
      }));
    } catch {
      // Falha de parse nao deve interromper a tela.
    }
  }, [module1StorageKey]);

  useEffect(() => {
    const remembered = module1Status?.remembered_selection;
    if (!remembered || typeof remembered !== "object") {
      return;
    }

    module1Access.setValues((prev) => ({
      certificate_thumbprint: prev.certificate_thumbprint || String(remembered.certificate_thumbprint || ""),
      procuration_cnpj: prev.procuration_cnpj || String(remembered.procuration_cnpj || "")
    }));
  }, [module1Status]);

  useEffect(() => {
    if (!module1StorageKey) {
      return;
    }

    const payload = {
      certificate_thumbprint: String(module1Access.values.certificate_thumbprint || ""),
      procuration_cnpj: String(module1Access.values.procuration_cnpj || "")
    };

    localStorage.setItem(module1StorageKey, JSON.stringify(payload));
  }, [module1StorageKey, module1Access.values.certificate_thumbprint, module1Access.values.procuration_cnpj]);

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
    setDashboardCardView("");
    localStorage.removeItem("esocial_access_token");
  }

  const isAdmin = String(currentUser?.role || "").toUpperCase() === "ADMIN";
  const dashboardCards = [
    {
      id: "module1",
      title: "Certificados",
      description: "Selecionar certificado e validar acesso"
    },
    {
      id: "module2",
      title: "Extracao de Dados",
      description: "Executar e acompanhar as extracoes"
    },
    {
      id: "invite",
      title: "Convidar Usuario",
      description: "Enviar novo acesso para o tenant"
    },
    {
      id: "users",
      title: "Usuarios",
      description: "Consultar usuarios ativos"
    },
    ...(isAdmin
      ? [
          {
            id: "approvals",
            title: "Aprovacoes",
            description: "Tratar solicitacoes de primeiro acesso"
          }
        ]
      : [])
  ];

  const selectedCard = dashboardCards.find((card) => card.id === dashboardCardView) || null;
  const latestModule2Result = module2Execution.result && typeof module2Execution.result === "object"
    ? module2Execution.result
    : null;

  function openDashboardCard(cardId) {
    setDashboardCardView(cardId);
    setActiveDashboardPanel(cardId);
  }

  function openModule2Details() {
    setModule2View("execute");
    openDashboardCard("module2");
  }

  function closeDashboardCardView() {
    setDashboardCardView("");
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
      await refreshSession(authToken);
    } catch (err) {
      module1Access.setError(err.message);
    } finally {
      module1Access.setLoading(false);
    }
  }

  async function submitModule2Execution(event) {
    event.preventDefault();
    await executeModule2Extraction();
  }

  function buildModule2Payload(rawValues) {
    const normalizedPartitionSize = Math.max(1, Math.min(2000, Number.parseInt(String(rawValues.partition_size || "500"), 10) || 500));
    const normalizedPartitionNumber = Math.max(1, Number.parseInt(String(rawValues.partition_number || "1"), 10) || 1);
    const tabelaRubrica = String(rawValues.tabela_rubrica || "TODAS").trim().toUpperCase();

    return {
      extraction_type: rawValues.extraction_type,
      reference_period: rawValues.reference_period,
      scope: rawValues.scope,
      tabela_rubrica: tabelaRubrica,
      partition_size: normalizedPartitionSize,
      partition_number: normalizedPartitionNumber
    };
  }

  async function executeModule2Extraction(overrides = {}) {
    module2Execution.setLoading(true);
    module2Execution.setError("");
    module2Execution.setResult(null);
    setModule2AutoProgress({ active: false, current: 0, total: 0 });
    module2AutoCancelRef.current = false;
    if (module2AutoCloseTimerRef.current) {
      clearTimeout(module2AutoCloseTimerRef.current);
      module2AutoCloseTimerRef.current = null;
    }

    const merged = { ...module2Execution.values, ...overrides };
    const payload = buildModule2Payload(merged);

    try {
      const data = await apiRequest("/api/modulo2/extrair", {
        method: "POST",
        body: JSON.stringify(payload),
        baseUrl: apiBaseUrl,
        token: authToken
      });

      module2Execution.setResult(data);
      module2Execution.setValues((prev) => ({
        ...prev,
        ...merged,
        tabela_rubrica: String(payload.tabela_rubrica || "TODAS"),
        partition_size: String(payload.partition_size),
        partition_number: String(payload.partition_number)
      }));
      setModule2View("summary");
    } catch (err) {
      module2Execution.setError(err.message);
    } finally {
      module2Execution.setLoading(false);
    }
  }

  async function executeModule2ExtractionAll() {
    module2Execution.setLoading(true);
    module2Execution.setError("");
    module2Execution.setResult(null);
    setModule2AutoProgress({ active: true, current: 0, total: 0 });
    module2AutoCancelRef.current = false;
    if (module2AutoCloseTimerRef.current) {
      clearTimeout(module2AutoCloseTimerRef.current);
      module2AutoCloseTimerRef.current = null;
    }

    const merged = { ...module2Execution.values, partition_number: "1" };
    const firstPayload = buildModule2Payload(merged);
    const shouldRunAllTables =
      firstPayload.extraction_type === "rubricas" &&
      String(firstPayload.tabela_rubrica || "").toUpperCase() === "TODAS";
    const tabelasAlvo = shouldRunAllTables ? RUBRICAS_TABELAS_ALVO : [String(firstPayload.tabela_rubrica || "1")];

    try {
      const aggregatedData = [];
      const autoBatches = [];
      let processedBatches = 0;
      let plannedBatches = 0;
      let totalAvailableGlobal = 0;
      let lastResponse = null;

      for (const tabela of tabelasAlvo) {
        if (module2AutoCancelRef.current) {
          break;
        }

        const payloadPrimeira = { ...firstPayload, tabela_rubrica: tabela, partition_number: 1 };
        const primeiraPagina = await apiRequest("/api/modulo2/extrair", {
          method: "POST",
          body: JSON.stringify(payloadPrimeira),
          baseUrl: apiBaseUrl,
          token: authToken
        });

        const totalPartitionsTabela = Math.max(1, Number.parseInt(String(primeiraPagina.total_partitions || "1"), 10) || 1);
        plannedBatches += totalPartitionsTabela;
        totalAvailableGlobal += Number(primeiraPagina.total_available || 0);

        if (Array.isArray(primeiraPagina.extracted_data)) {
          aggregatedData.push(...primeiraPagina.extracted_data);
        }
        autoBatches.push({
          tabela_rubrica: tabela,
          partition_number: 1,
          extracted_count: Number(primeiraPagina.extracted_count || (primeiraPagina.extracted_data || []).length || 0),
          total_available: Number(primeiraPagina.total_available || 0)
        });
        processedBatches += 1;
        lastResponse = primeiraPagina;
        setModule2AutoProgress({ active: true, current: processedBatches, total: plannedBatches || 1 });

        for (let partition = 2; partition <= totalPartitionsTabela; partition += 1) {
          if (module2AutoCancelRef.current) {
            break;
          }

          const payloadPagina = { ...payloadPrimeira, partition_number: partition };
          const pageData = await apiRequest("/api/modulo2/extrair", {
            method: "POST",
            body: JSON.stringify(payloadPagina),
            baseUrl: apiBaseUrl,
            token: authToken
          });

          if (Array.isArray(pageData.extracted_data)) {
            aggregatedData.push(...pageData.extracted_data);
          }
          autoBatches.push({
            tabela_rubrica: tabela,
            partition_number: partition,
            extracted_count: Number(pageData.extracted_count || (pageData.extracted_data || []).length || 0),
            total_available: Number(pageData.total_available || 0)
          });
          processedBatches += 1;
          lastResponse = pageData;
          setModule2AutoProgress({ active: true, current: processedBatches, total: plannedBatches || 1 });
        }
      }

      const autoCancelled = module2AutoCancelRef.current;
      const tabelasTexto = shouldRunAllTables
        ? `${tabelasAlvo.length} tabelas`
        : `tabela ${tabelasAlvo[0]}`;

      const finalResponse = {
        ...(lastResponse || {}),
        tabela_rubrica: firstPayload.tabela_rubrica,
        partition_number: 1,
        total_partitions: Math.max(1, autoBatches.length),
        total_available: totalAvailableGlobal,
        extracted_data: aggregatedData,
        extracted_count: aggregatedData.length,
        auto_batches: autoBatches,
        auto_processed_partitions: processedBatches,
        auto_cancelled: autoCancelled,
        message: autoCancelled
          ? `Extracao automatica interrompida em ${processedBatches}/${Math.max(processedBatches, plannedBatches)} lotes (${tabelasTexto}).`
          : `Extracao automatica concluida com ${processedBatches} lotes em ${tabelasTexto}.`
      };

      module2Execution.setResult(finalResponse);
      module2Execution.setValues((prev) => ({
        ...prev,
        ...merged,
        tabela_rubrica: String(firstPayload.tabela_rubrica || "TODAS"),
        partition_size: String(firstPayload.partition_size),
        partition_number: "1"
      }));
      setModule2View("summary");
    } catch (err) {
      module2Execution.setError(err.message);
    } finally {
      setModule2AutoProgress((prev) => ({ ...prev, active: false }));
      module2Execution.setLoading(false);
    }
  }

  async function syncModule2Rubricas() {
    setModule2Sync({ loading: true, error: "", result: null });
    try {
      const referencePeriod = String(module2Execution.values.reference_period || "").trim();
      const tabelaRubrica = String(module2Execution.values.tabela_rubrica || "TODAS").trim().toUpperCase();
      const data = await apiRequest("/api/modulo2/sincronizar-rubricas", {
        method: "POST",
        body: JSON.stringify({
          reference_period: referencePeriod,
          tabela_rubrica: tabelaRubrica,
          simulated_volume: 1200
        }),
        baseUrl: apiBaseUrl,
        token: authToken
      });
      setModule2Sync({ loading: false, error: "", result: data });
    } catch (err) {
      setModule2Sync({ loading: false, error: err.message, result: null });
    }
  }

  function resetModule2Execution() {
    module2Execution.setResult(null);
    module2Execution.setError("");
    module2Execution.setValues((prev) => ({ ...prev, partition_number: "1" }));
    module2AutoCancelRef.current = false;
    setModule2AutoProgress({ active: false, current: 0, total: 0 });
    setModule2View("execute");
  }

  function cancelModule2AutoExtraction() {
    module2AutoCancelRef.current = true;
  }

  async function goToModule2Partition(targetPartition) {
    const nextPartition = Math.max(1, Number.parseInt(String(targetPartition || 1), 10) || 1);
    await executeModule2Extraction({ partition_number: String(nextPartition) });
  }

  function resetModule1Validation() {
    module1Access.setResult(null);
    module1Access.setError("");
    module1Access.setLoading(false);
    module1CnpjRef.current?.focus();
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
            {dashboardCardView ? (
              <div className="execution-shell">
                <div className="execution-shell-header">
                  <div>
                    <strong>{selectedCard?.title || "Execucao"}</strong>
                    <p>{selectedCard?.description || "Tela operacional em execucao."}</p>
                  </div>
                  <button type="button" className="primary" onClick={closeDashboardCardView}>
                    Finalizar e voltar aos cards
                  </button>
                </div>
              </div>
            ) : (
              <>
                <div className="operation-card-grid" role="list" aria-label="Menu operacional por cards">
                  {dashboardCards.map((card) => (
                    <button
                      key={card.id}
                      type="button"
                      className="operation-card"
                      onClick={() => openDashboardCard(card.id)}
                    >
                      <strong>{card.title}</strong>
                      <span>{card.description}</span>
                    </button>
                  ))}
                </div>
                {latestModule2Result ? (
                  <div className="last-module2-strip" role="status" aria-live="polite">
                    <div>
                      <strong>Ultima extracao:</strong>
                      <span>{String(latestModule2Result.extraction_type || "dados_base").replaceAll("_", " ")} | {String(latestModule2Result.reference_period || "sem periodo")}</span>
                      <small>Status: {String(latestModule2Result.status || "SEM_STATUS").replaceAll("_", " ")} | Staging ID: {String(latestModule2Result.staging_id || "-")}</small>
                    </div>
                    <button type="button" className="action-link" onClick={openModule2Details}>
                      Ver detalhes
                    </button>
                  </div>
                ) : null}
              </>
            )}
          </article>

          {dashboardCardView === "module1" ? (
            <AccordionPanel
              id="module1"
              title="Modulo 1 - Certificado e Procuracoes"
              subtitle="Abrir para operar o acesso direto"
              collapsedLabel="Selecao de certificado, CNPJ de procuracao e validacao do acesso ficam aqui."
              activePanel={dashboardCardView || activeDashboardPanel}
              setActivePanel={dashboardCardView ? () => {} : setActiveDashboardPanel}
              panelClassName="panel-wide"
            >
              <p className="module1-context-note">A caixa abaixo exibe o estado operacional atual do modulo e, depois de validar, mostra a ultima execucao feita por voce.</p>
              <div className="panel-actions">
                <button type="button" className="action-link" onClick={reloadModule1Certificates} disabled={module1CertLoading}>
                  {module1CertLoading ? "Recarregando certificados..." : "Recarregar certificados"}
                </button>
              </div>
              {module1CertError ? <p className="error">{module1CertError}</p> : null}
              <form className="form" onSubmit={submitModule1Validation}>
                <Field label="1) Certificado digital escolhido">
                  <select {...module1Access.bind("certificate_thumbprint")} required>
                    <option value="">Selecione um certificado</option>
                    {module1Certificates.map((cert) => (
                      <option key={cert.thumbprint} value={cert.thumbprint} title={cert.subject}>
                        {formatCertificateOption(cert)}
                      </option>
                    ))}
                  </select>
                </Field>
                {!module1CertError && module1Certificates.length === 0 ? (
                  <p className="error">Nenhum certificado encontrado no repositorio Cert:\CurrentUser\My.</p>
                ) : null}
                <Field label="2) CNPJ da procuracao (opcional)">
                  <input
                    ref={module1CnpjRef}
                    placeholder="Somente numeros (14), se usar procuracao"
                    inputMode="numeric"
                    maxLength={14}
                    {...module1Access.bind("procuration_cnpj")}
                  />
                </Field>
                <p className="module2-helper-text">Se deixar em branco, o sistema valida e reutiliza o certificado direto da empresa.</p>
                <button className="primary" disabled={module1Access.loading}>
                  {module1Access.loading ? "Validando..." : "Validar Acesso do Modulo 1"}
                </button>
              </form>
              <Module1OperationalResult
                value={module1Access.result || module1Status}
                error={module1Access.error}
                onReloadCertificates={reloadModule1Certificates}
                onResetValidation={resetModule1Validation}
                onFocusCnpj={() => module1CnpjRef.current?.focus()}
                accessValues={module1Access.values}
              />
            </AccordionPanel>
          ) : null}

          {dashboardCardView === "module2" ? (
            <AccordionPanel
              id="module2"
              title="EXTRACAO DE DADOS"
              subtitle="Abrir para operar a proxima frente do produto"
              collapsedLabel="Este bloco vai concentrar a extracao de dados para os proximos modulos de negocio."
              activePanel={dashboardCardView || activeDashboardPanel}
              setActivePanel={dashboardCardView ? () => {} : setActiveDashboardPanel}
              panelClassName="panel-wide module2-preview"
            >
              <nav className="tab-row module2-tabs" aria-label="Extracao de Dados">
                <button className={module2View === "summary" ? "tab active" : "tab"} onClick={() => setModule2View("summary")} type="button">Resumo</button>
                <button className={module2View === "execute" ? "tab active" : "tab"} onClick={() => setModule2View("execute")} type="button">Executar</button>
              </nav>

              {module2View === "summary" ? (
                <>
                  <div className="module2-status-badge">Em preparacao</div>
                  <div className="module2-status-badge secondary">Extracao real: depende da definicao da estrutura final de armazenamento</div>
                  <p className="module2-preview-text">
                    Este modulo vai transformar a leitura operacional do eSocial em informacoes praticas para extracao e organizacao de dados.
                  </p>
                  <div className="module2-preview-grid">
                    <div>
                      <strong>Objetivo inicial</strong>
                      <p>Preparar a extracao dos dados base para uso em diferentes telas e rotinas.</p>
                    </div>
                    <div>
                      <strong>Sequencia tecnica</strong>
                      <p>Executar a coleta, validar o retorno e manter historico no banco.</p>
                    </div>
                    <div>
                      <strong>Proxima decisao</strong>
                      <p>Definir a primeira tela de coleta assistida para orientar o usuario em um fluxo multifuncao.</p>
                    </div>
                  </div>
                </>
              ) : (
                <>
                  <p className="module2-preview-text">
                    Escolha a configuracao da primeira extracao e receba a previa operacional para seguir com a implementacao.
                  </p>
                  <form className="form" onSubmit={submitModule2Execution}>
                    <Field label="Tipo de extracao">
                      <select {...module2Execution.bind("extraction_type")}>
                        <option value="dados_base">Dados base</option>
                        <option value="rubricas">Rubricas</option>
                        <option value="totalizadores">Totalizadores</option>
                        <option value="gestao_folha">Gestao de folha</option>
                      </select>
                    </Field>
                    <Field label="Periodo de referencia">
                      <input
                        placeholder="AAAA-MM"
                        inputMode="numeric"
                        pattern="[0-9]{4}-(0[1-9]|1[0-2])"
                        title="Informe no formato AAAA-MM"
                        maxLength={7}
                        required
                        {...module2Execution.bind("reference_period")}
                      />
                    </Field>
                    <p className="module2-helper-text">O periodo e obrigatorio para qualquer extracao e deve ser informado no formato AAAA-MM.</p>
                    <Field label="Tabela de rubrica">
                      <select {...module2Execution.bind("tabela_rubrica")}>
                        <option value="TODAS">Todas as tabelas</option>
                        <option value="1">Tabela 1</option>
                        <option value="2">Tabela 2</option>
                        <option value="4">Tabela 4</option>
                        <option value="10">Tabela 10</option>
                        <option value="19">Tabela 19</option>
                        <option value="22">Tabela 22</option>
                        <option value="EA001">Tabela EA001</option>
                      </select>
                    </Field>
                    <p className="module2-helper-text">A tabela ajuda a diferenciar a mesma rubrica em hierarquias distintas do eSocial.</p>
                    <Field label="Escopo">
                      <select {...module2Execution.bind("scope")}>
                        <option value="tenant_atual">Tenant atual</option>
                        <option value="empresa">Empresa</option>
                        <option value="periodo">Periodo</option>
                      </select>
                    </Field>
                    <div className="module2-partition-grid">
                      <Field label="Tamanho do lote">
                        <input
                          type="number"
                          min={1}
                          max={2000}
                          step={1}
                          {...module2Execution.bind("partition_size")}
                        />
                      </Field>
                      <Field label="Numero da particao">
                        <input
                          type="number"
                          min={1}
                          step={1}
                          {...module2Execution.bind("partition_number")}
                        />
                      </Field>
                    </div>
                      <th>Tabela</th>
                    <p className="module2-helper-text">A tela suporta paginação por partição. Use os campos acima e os botões de navegação no resultado.</p>
                    {module2AutoProgress.active ? (
                      <p className="module2-helper-text">Processando partições: {module2AutoProgress.current}/{module2AutoProgress.total || "..."}</p>
                    ) : null}
                    {module2Sync.error ? <p className="error">{module2Sync.error}</p> : null}
                    {module2Sync.result ? (
                      <p className="module2-helper-text">
                        Sincronizacao: {String(module2Sync.result.source_mode || "-")} | Antes: {String(module2Sync.result.total_before || 0)} | Inseridos: {String(module2Sync.result.inserted || 0)} | Atualizados: {String(module2Sync.result.updated || 0)} | Depois: {String(module2Sync.result.total_after || 0)}
                        <td>{String(batch.tabela_rubrica || tabelaRubrica || "-")}</td>
                      </p>
                    ) : null}
                    <div className="module2-action-row">
                      <button className="primary" disabled={module2Execution.loading}>
                        {module2Execution.loading ? "Preparando..." : "Executar Extracao"}
                      </button>
                      <button type="button" className="action-link" onClick={syncModule2Rubricas} disabled={module2Execution.loading || module2Sync.loading}>
                        {module2Sync.loading ? "Sincronizando..." : "Sincronizar Rubricas"}
                      </button>
                      <button type="button" className="action-link" onClick={executeModule2ExtractionAll} disabled={module2Execution.loading}>
                        {module2Execution.loading ? "Extraindo..." : "Extrair Tudo (auto)"}
                      </button>
                      {module2AutoProgress.active ? (
                        <button type="button" className="action-link" onClick={cancelModule2AutoExtraction}>
                          Interromper automatico
                        </button>
                      ) : null}
                      <button type="button" className="action-link" onClick={resetModule2Execution}>
                        Limpar
                      </button>
                    </div>
                  </form>
                  <Module2ExecutionResult
                    value={module2Execution.result}
                    error={module2Execution.error}
                    loading={module2Execution.loading}
                    onFirstPartition={() => goToModule2Partition(1)}
                    onPrevPartition={() => {
                      const current = Number.parseInt(String(module2Execution.result?.partition_number || module2Execution.values.partition_number || "1"), 10) || 1;
                      return goToModule2Partition(Math.max(1, current - 1));
                    }}
                    onNextPartition={() => {
                      const current = Number.parseInt(String(module2Execution.result?.partition_number || module2Execution.values.partition_number || "1"), 10) || 1;
                      const total = Number.parseInt(String(module2Execution.result?.total_partitions || "1"), 10) || 1;
                      return goToModule2Partition(Math.min(total, current + 1));
                    }}
                    onLastPartition={() => {
                      const total = Number.parseInt(String(module2Execution.result?.total_partitions || "1"), 10) || 1;
                      return goToModule2Partition(total);
                    }}
                  />
                </>
              )}
            </AccordionPanel>
          ) : null}

          {dashboardCardView === "invite" ? (
            <AccordionPanel
              id="invite"
              title="Convidar Usuario"
              subtitle="Abrir para enviar um novo acesso"
              collapsedLabel="Convite, heranca de tenant e perfil do novo usuario ficam aqui."
              activePanel={dashboardCardView || activeDashboardPanel}
              setActivePanel={dashboardCardView ? () => {} : setActiveDashboardPanel}
            >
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
            </AccordionPanel>
          ) : null}

          {dashboardCardView === "users" ? (
            <AccordionPanel
              id="users"
              title="Usuarios do Tenant"
              subtitle="Abrir para consultar acessos"
              collapsedLabel="Lista de usuarios ativos no ambiente da empresa."
              activePanel={dashboardCardView || activeDashboardPanel}
              setActivePanel={dashboardCardView ? () => {} : setActiveDashboardPanel}
            >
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
            </AccordionPanel>
          ) : null}

          {isAdmin && dashboardCardView === "approvals" ? (
            <AccordionPanel
              id="approvals"
              title="Aprovacoes de Primeiro Acesso"
              subtitle="Abrir para tratar pendencias"
              collapsedLabel="Fila operacional de solicitacoes pendentes para o admin revisar."
              activePanel={dashboardCardView || activeDashboardPanel}
              setActivePanel={dashboardCardView ? () => {} : setActiveDashboardPanel}
              panelClassName="panel-wide"
            >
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
            </AccordionPanel>
          ) : null}
        </section>
      )}
    </main>
  );
}
