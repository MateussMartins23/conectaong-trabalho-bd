import { useState } from 'react'
import { api, query } from '../api.js'
import Operacao from '../components/Operacao.jsx'
import { Campo, mudar } from '../components/Campos.jsx'
import { BotaoCarregar } from './comum.jsx'

const SECAO = 'Voluntários'
const VAZIO = { nome: '', email: '', senha: '', data_nascimento: '', contato: '' }

function CamposVoluntario({ form, setForm, comSenha }) {
  return (
    <>
      <Campo rotulo="Nome" obrigatorio value={form.nome} onChange={mudar(setForm, 'nome')} />
      <Campo rotulo="E-mail" obrigatorio type="email" placeholder="nome@email.com" value={form.email} onChange={mudar(setForm, 'email')} />
      {comSenha && (
        <Campo rotulo="Senha" obrigatorio type="password" dica="Guardada como hash SHA-256." value={form.senha} onChange={mudar(setForm, 'senha')} />
      )}
      <Campo rotulo="Data de nascimento" obrigatorio type="date" value={form.data_nascimento} onChange={mudar(setForm, 'data_nascimento')} />
      <Campo rotulo="Contato" placeholder="(27) 99999-9999" value={form.contato} onChange={mudar(setForm, 'contato')} />
    </>
  )
}

function Consultar() {
  const [termo, setTermo] = useState('')
  return (
    <Operacao secao={SECAO} titulo="Consultar voluntário" textoBotao="Consultar"
      descricao="Deixe em branco para listar todos, digite o id para um voluntário específico ou parte do nome para buscar."
      executar={() => api('GET', `/voluntarios${query({ termo })}`)}>
      <Campo rotulo="Id ou nome" placeholder="Ex.: 3 ou Mariana" value={termo} onChange={(e) => setTermo(e.target.value)} />
    </Operacao>
  )
}

function Adicionar() {
  const [form, setForm] = useState(VAZIO)
  return (
    <Operacao secao={SECAO} titulo="Adicionar voluntário" textoBotao="Adicionar voluntário"
      descricao="Cria o usuário de acesso e o perfil de voluntário juntos. Todo voluntário começa com 0 pontos, no nível inicial."
      executar={async () => {
        const r = await api('POST', '/voluntarios', form)
        if (r.ok) setForm(VAZIO)
        return r
      }}>
      <CamposVoluntario form={form} setForm={setForm} comSenha />
    </Operacao>
  )
}

function Editar() {
  const [id, setId] = useState('')
  const [form, setForm] = useState(null)
  const [aviso, setAviso] = useState('')

  async function carregar() {
    const { ok, data } = await api('GET', `/voluntarios${query({ termo: id })}`)
    const linha = ok && /^\d+$/.test(id) ? data.linhas[0] : null
    if (!linha) return setAviso(`Nenhum voluntário com id ${id}.`), setForm(null)
    const r = Object.fromEntries(data.colunas.map((c, i) => [c, linha[i] ?? '']))
    setAviso('')
    setForm({ nome: r.nome, email: r.email, data_nascimento: r.data_nascimento, contato: r.contato })
  }

  return (
    <Operacao secao={SECAO} titulo="Editar voluntário" textoBotao={form ? 'Salvar alterações' : 'Carregar dados'}
      descricao="Informe o id e carregue os dados atuais. Depois altere o que precisar e salve."
      executar={() => (form ? api('PUT', `/voluntarios/${id}`, form) : carregar().then(() => null))}>
      <div className="flex items-end gap-2 sm:col-span-2">
        <div className="flex-1">
          <Campo rotulo="Id do voluntário" obrigatorio type="number" min="1" value={id}
            onChange={(e) => { setId(e.target.value); setForm(null) }} />
        </div>
        {form && <BotaoCarregar onClick={carregar} />}
      </div>
      {aviso && <p className="text-sm text-tijolo sm:col-span-2">{aviso}</p>}
      {form && <CamposVoluntario form={form} setForm={setForm} />}
    </Operacao>
  )
}

function Deletar() {
  const [id, setId] = useState('')
  return (
    <Operacao secao={SECAO} titulo="Deletar voluntário" perigo textoBotao="Deletar voluntário"
      descricao="Só é possível deletar um voluntário sem candidaturas e sem resgates. Disponibilidades, habilidades e notificações dele saem junto."
      executar={() => (confirm(`Deletar o voluntário ${id}? Essa ação não pode ser desfeita.`) ? api('DELETE', `/voluntarios/${id}`) : null)}>
      <Campo rotulo="Id do voluntário" obrigatorio type="number" min="1" value={id} onChange={(e) => setId(e.target.value)} />
    </Operacao>
  )
}

export const operacoesVoluntarios = {
  secao: SECAO,
  itens: [
    { numero: 5, rotulo: 'Adicionar voluntário', Componente: Adicionar },
    { numero: 6, rotulo: 'Consultar voluntário', Componente: Consultar },
    { numero: 7, rotulo: 'Editar voluntário', Componente: Editar },
    { numero: 8, rotulo: 'Deletar voluntário', Componente: Deletar },
  ],
}
