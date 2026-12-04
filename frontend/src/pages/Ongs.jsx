import { useState } from 'react'
import { api, query } from '../api.js'
import Operacao from '../components/Operacao.jsx'
import { Campo, mudar } from '../components/Campos.jsx'
import { BotaoCarregar } from './comum.jsx'

const SECAO = 'ONGs'
const VAZIA = { nome: '', cnpj: '', area_atuacao: '', endereco: '', contato: '' }

function CamposOng({ form, setForm }) {
  return (
    <>
      <Campo rotulo="Nome" obrigatorio value={form.nome} onChange={mudar(setForm, 'nome')} />
      <Campo rotulo="CNPJ" obrigatorio placeholder="00.000.000/0000-00" value={form.cnpj} onChange={mudar(setForm, 'cnpj')} />
      <Campo rotulo="Área de atuação" placeholder="Educação, Saúde…" value={form.area_atuacao} onChange={mudar(setForm, 'area_atuacao')} />
      <Campo rotulo="Contato" placeholder="(27) 3000-0000" value={form.contato} onChange={mudar(setForm, 'contato')} />
      <Campo rotulo="Endereço" largo value={form.endereco} onChange={mudar(setForm, 'endereco')} />
    </>
  )
}

function Consultar() {
  const [termo, setTermo] = useState('')
  return (
    <Operacao secao={SECAO} titulo="Consultar ONG" textoBotao="Consultar"
      descricao="Deixe em branco para listar todas, digite o id para uma ONG específica ou parte do nome para buscar."
      executar={() => api('GET', `/ongs${query({ termo })}`)}>
      <Campo rotulo="Id ou nome" placeholder="Ex.: 12 ou Instituto" value={termo} onChange={(e) => setTermo(e.target.value)} />
    </Operacao>
  )
}

function Adicionar() {
  const [form, setForm] = useState(VAZIA)
  return (
    <Operacao secao={SECAO} titulo="Adicionar ONG" textoBotao="Adicionar ONG"
      descricao="O id é gerado automaticamente. O CNPJ não pode se repetir."
      executar={async () => {
        const r = await api('POST', '/ongs', form)
        if (r.ok) setForm(VAZIA)
        return r
      }}>
      <CamposOng form={form} setForm={setForm} />
    </Operacao>
  )
}

function Editar() {
  const [id, setId] = useState('')
  const [form, setForm] = useState(null)
  const [aviso, setAviso] = useState('')

  async function carregar() {
    const { ok, data } = await api('GET', `/ongs${query({ termo: id })}`)
    const linha = ok && /^\d+$/.test(id) ? data.linhas[0] : null
    if (!linha) return setAviso(`Nenhuma ONG com id ${id}.`), setForm(null)
    const r = Object.fromEntries(data.colunas.map((c, i) => [c, linha[i] ?? '']))
    setAviso('')
    setForm({ nome: r.nome, cnpj: r.cnpj, area_atuacao: r.area_atuacao, endereco: r.endereco, contato: r.contato })
  }

  return (
    <Operacao secao={SECAO} titulo="Editar ONG" textoBotao={form ? 'Salvar alterações' : 'Carregar dados'}
      descricao="Informe o id e carregue os dados atuais. Depois altere o que precisar e salve."
      executar={() => (form ? api('PUT', `/ongs/${id}`, form) : carregar().then(() => null))}>
      <div className="flex items-end gap-2 sm:col-span-2">
        <div className="flex-1">
          <Campo rotulo="Id da ONG" obrigatorio type="number" min="1" value={id}
            onChange={(e) => { setId(e.target.value); setForm(null) }} />
        </div>
        {form && <BotaoCarregar onClick={carregar} />}
      </div>
      {aviso && <p className="text-sm text-tijolo sm:col-span-2">{aviso}</p>}
      {form && <CamposOng form={form} setForm={setForm} />}
    </Operacao>
  )
}

function Deletar() {
  const [id, setId] = useState('')
  return (
    <Operacao secao={SECAO} titulo="Deletar ONG" perigo textoBotao="Deletar ONG"
      descricao="Só é possível deletar uma ONG sem vagas e sem representantes vinculados. O relatório de impacto dela é removido junto."
      executar={() => (confirm(`Deletar a ONG ${id}? Essa ação não pode ser desfeita.`) ? api('DELETE', `/ongs/${id}`) : null)}>
      <Campo rotulo="Id da ONG" obrigatorio type="number" min="1" value={id} onChange={(e) => setId(e.target.value)} />
    </Operacao>
  )
}

export const operacoesOngs = {
  secao: SECAO,
  itens: [
    { numero: 1, rotulo: 'Adicionar ONG', Componente: Adicionar },
    { numero: 2, rotulo: 'Consultar ONG', Componente: Consultar },
    { numero: 3, rotulo: 'Editar ONG', Componente: Editar },
    { numero: 4, rotulo: 'Deletar ONG', Componente: Deletar },
  ],
}
