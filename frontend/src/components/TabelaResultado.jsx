// Cores dos status conhecidos (vaga e candidatura), para leitura rapida na tabela
const SELO = {
  cumprida: 'bg-mangue text-white',
  aprovada: 'bg-mangue-claro text-mangue-escuro',
  aberta: 'bg-mangue-claro text-mangue-escuro',
  pendente: 'bg-ipe/25 text-[#7a5a0c]',
  encerrada: 'bg-mata/8 text-mata',
  recusada: 'bg-tijolo/12 text-tijolo',
  cancelada: 'bg-musgo/12 text-musgo',
}

// coluna principal ganha selo cheio; colunas de apoio (status_vaga...) ganham so um ponto colorido
const ehSelo = (c) => c === 'situacao' || c === 'status'
const ehApoio = (c) => c.startsWith('status_')
const PONTO = {
  aberta: 'bg-mangue', aprovada: 'bg-mangue', encerrada: 'bg-mata/50',
  pendente: 'bg-ipe', recusada: 'bg-tijolo', cancelada: 'bg-musgo/50',
}

// nomes de coluna do banco -> rotulo legivel em portugues
const ROTULOS = {
  id: 'Id', id_ong: 'Id', id_vaga: 'Id', nome: 'Nome', cnpj: 'CNPJ', area_atuacao: 'Área de atuação',
  endereco: 'Endereço', contato: 'Contato', vagas: 'Vagas', email: 'E-mail', data_nascimento: 'Nascimento',
  pontuacao: 'Pontuação', nivel: 'Nível', voluntario: 'Voluntário', vaga: 'Vaga', ong: 'ONG',
  status_vaga: 'Status da vaga', status_candidatura: 'Status da candidatura', situacao: 'Situação', status: 'Status',
  candidaturas: 'Candidaturas', horas: 'Horas', certificados: 'Certificados', vagas_abertas: 'Vagas abertas',
  titulo: 'Título', tipo: 'Tipo', local: 'Local', data_hora_inicio: 'Início', data_hora_fim: 'Fim',
  codigo_validacao: 'Código de validação', horas_validadas: 'Horas validadas', inscritos: 'Inscritos',
  voluntarios_atendidos: 'Voluntários atendidos', nota_media: 'Nota média',
}
const titulo = (c) => ROTULOS[c] ?? c.charAt(0).toUpperCase() + c.slice(1).replace(/_/g, ' ')

function formatar(v) {
  if (typeof v === 'string') {
    let m = v.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/)
    if (m) return `${m[3]}/${m[2]}/${m[1]} ${m[4]}:${m[5]}`
    m = v.match(/^(\d{4})-(\d{2})-(\d{2})$/)
    if (m) return `${m[3]}/${m[2]}/${m[1]}`
  }
  if (typeof v === 'number' && !Number.isInteger(v)) return v.toLocaleString('pt-BR', { minimumFractionDigits: 1 })
  return String(v)
}

export default function TabelaResultado({ colunas, linhas }) {
  if (!linhas.length) {
    return (
      <div className="rounded-2xl border border-dashed border-linha bg-white/50 px-6 py-12 text-center">
        <p className="font-display text-lg font-semibold">Nenhum registro encontrado</p>
        <p className="mt-1 text-sm text-musgo">Ajuste o filtro e consulte de novo.</p>
      </div>
    )
  }

  const numerica = colunas.map((_, i) => linhas.every((l) => l[i] === null || typeof l[i] === 'number'))

  return (
    <div className="overflow-hidden rounded-2xl border border-linha bg-white shadow-[0_1px_2px_rgba(19,38,31,0.04),0_8px_24px_-12px_rgba(19,38,31,0.12)]">
      <div className="max-h-[62vh] overflow-auto">
        <table className="min-w-full text-[14px]">
          <thead className="sticky top-0 z-10 bg-white/95 backdrop-blur">
            <tr>
              {colunas.map((c, i) => (
                <th key={c}
                  className={`whitespace-nowrap border-b border-linha px-4 py-3 text-[13px] font-medium text-musgo ${numerica[i] ? 'text-right' : 'text-left'}`}>
                  {titulo(c)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-linha/70">
            {linhas.map((linha, i) => (
              <tr key={i} className="transition-colors hover:bg-mangue-claro/45">
                {linha.map((v, j) => (
                  <td key={j} className={`whitespace-nowrap px-4 py-2.5 ${numerica[j] ? 'text-right tabular-nums' : ''}`}>
                    {v === null ? (
                      <span className="text-musgo/40">—</span>
                    ) : ehSelo(colunas[j]) && SELO[v] ? (
                      <span className={`inline-flex rounded-full px-2.5 py-0.5 text-[12.5px] font-medium ${SELO[v]}`}>{v}</span>
                    ) : ehApoio(colunas[j]) && PONTO[v] ? (
                      <span className="inline-flex items-center gap-2 text-musgo">
                        <span className={`size-1.5 rounded-full ${PONTO[v]}`} />{v}
                      </span>
                    ) : (
                      formatar(v)
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="border-t border-linha bg-folha/50 px-4 py-2.5 text-[13px] text-musgo">
        {linhas.length} {linhas.length === 1 ? 'registro' : 'registros'}
      </div>
    </div>
  )
}
