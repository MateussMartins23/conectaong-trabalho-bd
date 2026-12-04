import { useState } from 'react'
import { operacoesOngs } from './pages/Ongs.jsx'
import { operacoesVoluntarios } from './pages/Voluntarios.jsx'
import { operacoesInformacoes } from './pages/Informacoes.jsx'

// mesma numeracao do menu do terminal (consumo.py)
const SECOES = [operacoesOngs, operacoesVoluntarios, operacoesInformacoes]
const TODAS = SECOES.flatMap((s) => s.itens)

function Marca() {
  return (
    <div className="flex items-center gap-3">
      {/* duas folhas que se tocam: ONG e voluntario */}
      <svg className="size-9" viewBox="0 0 36 36" fill="none" aria-hidden="true">
        <path d="M18 31C9 27 6 18 10 7c8 3 11 12 8 24Z" fill="#0f6b5c" />
        <path d="M18 31c9-4 12-13 8-24-8 3-11 12-8 24Z" fill="#e2b23a" />
      </svg>
      <div>
        <p className="font-display text-xl font-semibold leading-none tracking-tight text-white">ConectaONG</p>
        <p className="mt-1 text-[13px] text-folha/55">Painel do banco de dados</p>
      </div>
    </div>
  )
}

function Navegacao({ ativa, escolher }) {
  return (
    <nav className="space-y-7">
      {SECOES.map((s) => (
        <div key={s.secao}>
          <p className="mb-2 px-3 text-[13px] text-folha/45">{s.secao}</p>
          <ul className="space-y-0.5">
            {s.itens.map((o) => {
              const sel = o.numero === ativa
              return (
                <li key={o.numero}>
                  <button onClick={() => escolher(o.numero)} aria-current={sel ? 'page' : undefined}
                    className={`group relative flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-[14.5px] transition-colors ${
                      sel ? 'bg-white/8 text-white' : 'text-folha/70 hover:bg-white/4 hover:text-folha'
                    }`}>
                    <span className={`absolute inset-y-1.5 left-0 w-0.75 rounded-full bg-ipe transition-opacity ${sel ? 'opacity-100' : 'opacity-0'}`} />
                    <span className={`w-5 text-right text-[13px] tabular-nums ${sel ? 'text-ipe' : 'text-folha/35'}`}>{o.numero}</span>
                    {o.rotulo}
                  </button>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </nav>
  )
}

export default function App() {
  const [ativa, setAtiva] = useState(2)
  const [menuAberto, setMenuAberto] = useState(false)
  const atual = TODAS.find((o) => o.numero === ativa)

  function escolher(n) {
    setAtiva(n)
    setMenuAberto(false)
    window.scrollTo({ top: 0 })
  }

  return (
    <div className="min-h-screen">
      {/* barra lateral (desktop) */}
      <aside className="fixed inset-y-0 left-0 hidden w-72 flex-col bg-mata px-5 py-7 lg:flex">
        <div className="px-3"><Marca /></div>
        <div className="mt-10 flex-1 overflow-y-auto"><Navegacao ativa={ativa} escolher={escolher} /></div>
        <p className="px-3 pt-6 text-xs leading-relaxed text-folha/40">
          Os números seguem o menu do terminal (consumo.py).
        </p>
      </aside>

      {/* topo + menu (celular e tablet) */}
      <header className="sticky top-0 z-40 bg-mata px-5 py-4 lg:hidden">
        <div className="flex items-center justify-between">
          <Marca />
          <button onClick={() => setMenuAberto((v) => !v)} aria-expanded={menuAberto}
            className="rounded-lg border border-white/15 px-3 py-2 text-sm text-folha">
            {menuAberto ? 'Fechar' : `${atual.numero} · Menu`}
          </button>
        </div>
        {menuAberto && <div className="max-h-[70vh] overflow-y-auto pb-2 pt-6"><Navegacao ativa={ativa} escolher={escolher} /></div>}
      </header>

      <main className="lg:pl-72">
        <div className="mx-auto max-w-6xl px-5 py-10 sm:px-10 lg:py-14">
          {/* todas as telas ficam montadas para guardar formulario e resultado ao trocar */}
          {TODAS.map(({ numero, Componente }) => (
            <div key={numero} hidden={numero !== ativa}>
              <Componente />
            </div>
          ))}
        </div>
      </main>
    </div>
  )
}
