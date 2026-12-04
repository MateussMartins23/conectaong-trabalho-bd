import { useEffect, useState } from 'react'

const PALAVRAS = new RegExp(
  "('(?:[^']|'')*')|\\b(SELECT|FROM|WHERE|LEFT|JOIN|ON|AND|OR|AS|ORDER|BY|GROUP|LIMIT|CASE|WHEN|THEN|ELSE|END|INSERT|INTO|VALUES|UPDATE|SET|DELETE|COUNT|SUM|COALESCE|MAX|FILTER|DESC|ASC|IS|NOT|NULL|CAST|LOCK|TABLE|IN|EXCLUSIVE|MODE|ILIKE|EXISTS|DISTINCT|TEXT)\\b|\\b(\\d+(?:\\.\\d+)?)\\b",
  'gi',
)

// realce simples: palavras-chave em ipe, textos em verde claro, numeros em areia
function realcar(sql) {
  const partes = []
  let ultimo = 0
  for (const m of sql.matchAll(PALAVRAS)) {
    if (m.index > ultimo) partes.push(sql.slice(ultimo, m.index))
    const cor = m[1] ? 'text-[#9ad8c4]' : m[2] ? 'text-ipe' : 'text-[#e8cfa0]'
    partes.push(<span key={m.index} className={cor}>{m[0]}</span>)
    ultimo = m.index + m[0].length
  }
  partes.push(sql.slice(ultimo))
  return partes
}

// remove a indentacao comum que vem do codigo Python
function desindentar(sql) {
  const linhas = sql.split('\n')
  const recuos = linhas.slice(1).filter((l) => l.trim()).map((l) => l.match(/^ */)[0].length)
  const min = recuos.length ? Math.min(...recuos) : 0
  // primeira linha fica rente; as outras mantem so o recuo relativo entre si
  return [linhas[0].trim(), ...linhas.slice(1).map((l) => l.slice(min))].join('\n').trim()
}

export default function PainelSql({ aberto, aoFechar, sql, titulo }) {
  const [copiado, setCopiado] = useState(false)

  useEffect(() => {
    if (!aberto) return
    const tecla = (e) => e.key === 'Escape' && aoFechar()
    window.addEventListener('keydown', tecla)
    return () => window.removeEventListener('keydown', tecla)
  }, [aberto, aoFechar])

  function copiar() {
    navigator.clipboard.writeText(sql.map(desindentar).join(';\n\n') + ';')
    setCopiado(true)
    setTimeout(() => setCopiado(false), 1600)
  }

  return (
    <div className={`fixed inset-0 z-50 transition-[visibility] duration-300 ${aberto ? 'visible' : 'pointer-events-none invisible'}`} aria-hidden={!aberto}>
      <div onClick={aoFechar}
        className={`absolute inset-0 bg-mata/40 backdrop-blur-[2px] transition-opacity duration-300 ${aberto ? 'opacity-100' : 'opacity-0'}`} />
      <aside role="dialog" aria-label="Consulta executada"
        className={`absolute inset-y-0 right-0 flex w-full max-w-[720px] flex-col bg-mata text-folha shadow-2xl transition-transform duration-300 ease-out ${aberto ? 'translate-x-0' : 'translate-x-full'}`}>
        <header className="flex items-start justify-between gap-4 border-b border-white/10 px-7 py-6">
          <div>
            <h2 className="font-display text-2xl font-semibold tracking-tight">Consulta executada</h2>
            <p className="mt-1 text-sm text-folha/60">
              {titulo} · {sql.length} {sql.length === 1 ? 'comando enviado' : 'comandos enviados'} ao banco
            </p>
          </div>
          <button onClick={aoFechar} aria-label="Fechar"
            className="rounded-lg p-2 text-folha/60 transition-colors hover:bg-white/10 hover:text-folha">
            <svg className="size-5" viewBox="0 0 20 20" fill="none">
              <path d="M5 5l10 10M15 5L5 15" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
            </svg>
          </button>
        </header>

        <div className="flex-1 space-y-4 overflow-auto px-7 py-6">
          {sql.length ? (
            sql.map((s, i) => (
              <div key={i} className="rounded-xl border border-white/8 bg-black/20">
                {sql.length > 1 && (
                  <div className="border-b border-white/8 px-4 py-2 text-xs text-folha/45">Comando {i + 1}</div>
                )}
                <pre className="whitespace-pre-wrap break-words px-4 py-3.5 font-mono text-[13px] leading-[1.7] text-folha/90">
                  {realcar(desindentar(s))};
                </pre>
              </div>
            ))
          ) : (
            <p className="text-sm text-folha/60">Nenhum comando chegou ao banco.</p>
          )}
        </div>

        <footer className="flex items-center justify-between border-t border-white/10 px-7 py-4">
          <span className="text-xs text-folha/45">Esc fecha o painel</span>
          <button onClick={copiar} disabled={!sql.length}
            className="rounded-lg bg-ipe px-4 py-2 text-sm font-semibold text-mata transition hover:brightness-105 disabled:opacity-40">
            {copiado ? 'SQL copiado' : 'Copiar SQL'}
          </button>
        </footer>
      </aside>
    </div>
  )
}
