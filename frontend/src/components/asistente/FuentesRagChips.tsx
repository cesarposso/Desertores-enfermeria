import { BookOpenCheck } from 'lucide-react'
import type { FuenteRAG } from '../../api/cliente'

interface Props {
  fuentes: FuenteRAG[]
}

export default function FuentesRagChips({ fuentes }: Props) {
  if (!fuentes || fuentes.length === 0) return null

  return (
    <div className="bento-card space-y-3 p-5">
      <div className="flex items-center gap-2 border-b border-black/5 pb-2.5 dark:border-white/10">
        <BookOpenCheck
          className="h-4 w-4 text-teal-700 dark:text-teal-300"
          aria-hidden="true"
        />
        <h3 className="text-sm font-semibold text-zinc-900 dark:text-[#F4F4F5]">
          Fuentes pedagógicas consultadas (RAG)
        </h3>
      </div>

      <div className="grid grid-cols-1 gap-2.5">
        {fuentes.map((f, idx) => (
          <div
            key={`${f.id_documento}-${f.seccion}-${idx}`}
            className="rounded-2xl border border-teal-200/70 bg-teal-50/50 p-3 text-xs dark:border-teal-400/20 dark:bg-teal-500/10"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-teal-950 dark:text-teal-200">
                {f.titulo} · <span className="font-medium">{f.seccion}</span>
              </span>
              <span className="rounded-full border border-teal-300/70 bg-white/80 px-2 py-0.5 text-[11px] font-semibold tabular-nums text-teal-900 dark:border-teal-400/30 dark:bg-teal-950/60 dark:text-teal-200">
                {Math.max(0, Math.round(f.similitud * 100))}% afinidad
              </span>
            </div>
            <p className="mt-1.5 line-clamp-3 leading-relaxed text-zinc-700 dark:text-zinc-300">
              {f.fragmento}
            </p>
          </div>
        ))}
      </div>
    </div>
  )
}
