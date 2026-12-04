import { useCallback, useState } from 'react'
import TabelaResultado from './TabelaResultado.jsx'
import PainelSql from './PainelSql.jsx'

// Tela padrao de cada opcao do menu: titulo, formulario, executar e resultado.
// "executar" devolve a promessa de api(...). Depois da execucao aparece o botao
// "Visualizar consulta", que abre o SQL que o backend rodou de verdade.
export default function Operacao({ secao, titulo, descricao, executar, textoBotao = 'Executar', perigo, children }) {
  const [carregando, setCarregando] = useState(false)
  const [resultado, setResultado] = useState(null)
  const [verSql, setVerSql] = useState(false)
  const fechar = useCallback(() => setVerSql(false), [])

  async function enviar(e) {
    e.preventDefault()
    setCarregando(true)
    const r = await executar()
    if (r) setResultado(r)
    setCarregando(false)
  }

  const data = resultado?.data
  const sql = data?.sql ?? []

  return (
    <section>
      <header className="mb-8">
        <p className="text-sm text-musgo">{secao}</p>
        <h1 className="mt-1 font-display text-[2.6rem] font-semibold leading-[1.05] tracking-[-0.02em]">{titulo}</h1>
        {descricao && <p className="mt-3 max-w-[62ch] text-[15px] leading-relaxed text-musgo">{descricao}</p>}
      </header>

      <form onSubmit={enviar}>
        <div className="grid max-w-3xl gap-x-5 gap-y-4 sm:grid-cols-2">{children}</div>

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <button type="submit" disabled={carregando}
            className={`inline-flex h-11 items-center gap-2 rounded-lg px-5 text-[15px] font-semibold text-white shadow-sm transition disabled:opacity-60 ${
              perigo ? 'bg-tijolo hover:bg-[#9a3825]' : 'bg-mangue hover:bg-mangue-escuro'
            }`}>
            {carregando && <span className="size-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />}
            {carregando ? 'Executando' : textoBotao}
          </button>

          {resultado && (
            <button type="button" onClick={() => setVerSql(true)}
              className="inline-flex h-11 items-center gap-2 rounded-lg border border-linha bg-white px-4 text-[15px] font-medium text-mata transition hover:border-mangue/50 hover:text-mangue">
              <svg className="size-4" viewBox="0 0 16 16" fill="none">
                <path d="M5.5 4L2 8l3.5 4M10.5 4L14 8l-3.5 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              Visualizar consulta
              <span className="rounded-full bg-mangue-claro px-2 text-xs font-semibold text-mangue-escuro tabular-nums">{sql.length}</span>
            </button>
          )}
        </div>
      </form>

      {resultado && (
        <div className="mt-10 space-y-4">
          {!resultado.ok && (
            <div role="alert" className="flex gap-3 rounded-xl border border-tijolo/25 bg-tijolo/6 px-4 py-3.5 text-[15px] text-tijolo">
              <svg className="mt-0.5 size-5 shrink-0" viewBox="0 0 20 20" fill="none">
                <circle cx="10" cy="10" r="7.5" stroke="currentColor" strokeWidth="1.5" />
                <path d="M10 6.5v4.5M10 13.5v.01" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
              </svg>
              {data.detail}
            </div>
          )}
          {resultado.ok && data.mensagem && (
            <div role="status" className="flex gap-3 rounded-xl border border-mangue/20 bg-mangue-claro/70 px-4 py-3.5 text-[15px] text-mangue-escuro">
              <svg className="mt-0.5 size-5 shrink-0" viewBox="0 0 20 20" fill="none">
                <circle cx="10" cy="10" r="7.5" stroke="currentColor" strokeWidth="1.5" />
                <path d="M6.8 10.2l2.2 2.2 4.2-4.6" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              {data.mensagem}
            </div>
          )}
          {resultado.ok && data.colunas && <TabelaResultado colunas={data.colunas} linhas={data.linhas} />}
        </div>
      )}

      <PainelSql aberto={verSql} aoFechar={fechar} sql={sql} titulo={titulo} />
    </section>
  )
}
