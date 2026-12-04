import { useEffect, useState } from 'react'
import { api } from '../api.js'

export function BotaoCarregar({ onClick }) {
  return (
    <button type="button" onClick={onClick}
      className="h-11 rounded-lg border border-linha bg-white px-4 text-[15px] font-medium text-mata transition hover:border-mangue/50 hover:text-mangue">
      Recarregar
    </button>
  )
}

// lista de ONGs para os campos de selecao (uma busca so, compartilhada)
let pedidoOngs = null
export function useOngs() {
  const [ongs, setOngs] = useState([])
  useEffect(() => {
    pedidoOngs ??= api('GET', '/ongs')
    pedidoOngs.then(({ ok, data }) => ok && setOngs(data.linhas.map((l) => [String(l[0]), `${l[0]} · ${l[1]}`])))
  }, [])
  return ongs
}
