const estilo =
  'h-11 w-full rounded-lg border border-linha bg-white px-3.5 text-[15px] text-mata shadow-[inset_0_1px_0_rgba(19,38,31,0.03)] transition-colors placeholder:text-musgo/50 hover:border-musgo/40 focus:border-mangue focus:outline-none focus:ring-4 focus:ring-mangue/12'

export function Campo({ rotulo, obrigatorio, dica, largo, ...props }) {
  return (
    <label className={`flex flex-col gap-1.5 ${largo ? 'sm:col-span-2' : ''}`}>
      <span className="text-[13px] font-medium text-musgo">
        {rotulo}
        {obrigatorio && <span className="ml-0.5 text-tijolo">*</span>}
      </span>
      <input className={estilo} required={obrigatorio} {...props} />
      {dica && <span className="text-xs text-musgo/80">{dica}</span>}
    </label>
  )
}

export function Selecao({ rotulo, opcoes, ...props }) {
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-[13px] font-medium text-musgo">{rotulo}</span>
      <div className="relative">
        <select className={`${estilo} appearance-none pr-10`} {...props}>
          {opcoes.map(([valor, texto]) => (
            <option key={valor} value={valor}>
              {texto}
            </option>
          ))}
        </select>
        <svg className="pointer-events-none absolute right-3.5 top-1/2 size-4 -translate-y-1/2 text-musgo" viewBox="0 0 16 16" fill="none">
          <path d="M4 6l4 4 4-4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
    </label>
  )
}

// atualiza um campo de um objeto de formulario: onChange={mudar(setForm, 'nome')}
export const mudar = (setForm, campo) => (e) => setForm((f) => ({ ...f, [campo]: e.target.value }))
