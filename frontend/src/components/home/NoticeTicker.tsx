import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { api } from '../../services/api'
import './NoticeTicker.css'

interface NoticeItem {
  id: number
  title: string
}

// 홈 맨 위 공지 한 줄: 공지사항 API의 최신 3건을 5초마다 넘긴다
export default function NoticeTicker({ onGoNotice }: { onGoNotice: () => void }) {
  const [items, setItems] = useState<NoticeItem[]>([])
  const [idx, setIdx] = useState(0)
  const [closed, setClosed] = useState(() => sessionStorage.getItem('cw-notice-closed') === '1')

  useEffect(() => {
    api.get<NoticeItem[]>('/notices?category=notice')
      .then(d => setItems(d.slice(0, 3)))
      .catch(() => setItems([]))
  }, [])

  useEffect(() => {
    if (items.length < 2) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const t = window.setInterval(() => setIdx(i => (i + 1) % items.length), 5000)
    return () => window.clearInterval(t)
  }, [items.length])

  if (closed || items.length === 0) return null
  const cur = items[idx % items.length]

  return (
    <div className="notice-ticker">
      <div className="notice-ticker-inner">
        <b>[공지]</b>
        <button className="notice-ticker-title" onClick={onGoNotice}>{cur.title}</button>
        {items.length > 1 && <span className="notice-ticker-count">{(idx % items.length) + 1} / {items.length}</span>}
        <button
          className="notice-ticker-close"
          aria-label="공지 닫기"
          onClick={() => { sessionStorage.setItem('cw-notice-closed', '1'); setClosed(true) }}
        >
          <X size={16} />
        </button>
      </div>
    </div>
  )
}
