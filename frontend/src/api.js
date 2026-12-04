// Chamada unica para a API. Sempre devolve { ok, data }, onde data pode ter:
// colunas, linhas, mensagem, detail (erro) e sql (lista de comandos executados no banco).
export async function api(metodo, caminho, corpo) {
  try {
    const resp = await fetch(`/api${caminho}`, {
      method: metodo,
      headers: corpo ? { 'Content-Type': 'application/json' } : undefined,
      body: corpo ? JSON.stringify(corpo) : undefined,
    })
    const data = await resp.json().catch(() => ({}))
    if (!resp.ok && typeof data.detail !== 'string') {
      data.detail = Array.isArray(data.detail)
        ? data.detail.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join('; ')
        : `Erro ${resp.status}`
    }
    return { ok: resp.ok, data }
  } catch {
    return { ok: false, data: { detail: 'API fora do ar. Rode: uvicorn servidor:app --reload --port 8000' } }
  }
}

// monta "?a=1&b=2" ignorando valores vazios
export function query(params) {
  const q = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined),
  ).toString()
  return q ? `?${q}` : ''
}
