import { useState } from 'react'
import { api, query } from '../api.js'
import Operacao from '../components/Operacao.jsx'
import { Campo, Selecao } from '../components/Campos.jsx'
import { useOngs } from './comum.jsx'

const SECAO = 'Informações'

function Ranking() {
  const [criterio, setCriterio] = useState('candidaturas')
  return (
    <Operacao secao={SECAO} titulo="Ranking de voluntários" textoBotao="Gerar ranking"
      descricao="Os 10 voluntários com mais participação, contando apenas vagas encerradas."
      executar={() => api('GET', `/info/ranking${query({ criterio })}`)}>
      <Selecao rotulo="Ordenar por" value={criterio} onChange={(e) => setCriterio(e.target.value)}
        opcoes={[['candidaturas', 'Mais candidaturas'], ['horas', 'Mais horas validadas'], ['certificados', 'Mais certificados']]} />
    </Operacao>
  )
}

function VagasAtivas() {
  const ongs = useOngs()
  const [ong, setOng] = useState('')
  return (
    <Operacao secao={SECAO} titulo="Vagas abertas por ONG" textoBotao="Consultar"
      descricao="Sem uma ONG escolhida, mostra quantas vagas abertas cada ONG tem. Com uma ONG, lista as vagas dela por data."
      executar={() => api('GET', `/info/vagas-ativas${query({ ong })}`)}>
      <Selecao rotulo="ONG" value={ong} onChange={(e) => setOng(e.target.value)} opcoes={[['', 'Todas as ONGs'], ...ongs]} />
    </Operacao>
  )
}

function VoluntariosDaOng() {
  const ongs = useOngs()
  const [ong, setOng] = useState('')
  const [situacao, setSituacao] = useState('todos')
  const escolhida = ong || ongs[0]?.[0] || ''
  return (
    <Operacao secao={SECAO} titulo="Voluntários de uma ONG" textoBotao="Consultar"
      descricao="Cumprida é a candidatura aprovada em vaga já encerrada. Aprovada é a candidatura aprovada em vaga ainda aberta."
      executar={() => api('GET', `/info/voluntarios-ong${query({ ong: escolhida, situacao })}`)}>
      <Selecao rotulo="ONG" value={escolhida} onChange={(e) => setOng(e.target.value)} opcoes={ongs} />
      <Selecao rotulo="Situação" value={situacao} onChange={(e) => setSituacao(e.target.value)}
        opcoes={[['todos', 'Todas as situações'], ['cumprida', 'Cumprida'], ['aprovada', 'Aprovada'],
          ['pendente', 'Pendente'], ['recusada', 'Recusada'], ['cancelada', 'Cancelada']]} />
    </Operacao>
  )
}

function Certificados() {
  const [termo, setTermo] = useState('')
  return (
    <Operacao secao={SECAO} titulo="Certificados por voluntário" textoBotao="Consultar"
      descricao="Deixe em branco para listar todos, digite o id do voluntário ou parte do nome para buscar."
      executar={() => api('GET', `/info/certificados${query({ termo })}`)}>
      <Campo rotulo="Id ou nome do voluntário" placeholder="Ex.: 3 ou Mariana" value={termo} onChange={(e) => setTermo(e.target.value)} />
    </Operacao>
  )
}

function Participacao() {
  return (
    <Operacao secao={SECAO} titulo="Participação por ONG" textoBotao="Gerar resumo"
      descricao="Para cada ONG: vagas criadas, candidaturas recebidas, voluntários com presença validada, horas validadas e a nota média que os voluntários deram. As ONGs com mais horas aparecem primeiro."
      executar={() => api('GET', '/info/participacao-ongs')} />
  )
}

export const operacoesInformacoes = {
  secao: SECAO,
  itens: [
    { numero: 9, rotulo: 'Ranking de voluntários', Componente: Ranking },
    { numero: 10, rotulo: 'Vagas abertas por ONG', Componente: VagasAtivas },
    { numero: 11, rotulo: 'Voluntários de uma ONG', Componente: VoluntariosDaOng },
    { numero: 12, rotulo: 'Certificados', Componente: Certificados },
    { numero: 13, rotulo: 'Participação por ONG', Componente: Participacao },
  ],
}
