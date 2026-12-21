import { useEffect, useMemo, useState } from 'react'
import { ChevronRight, Info } from 'lucide-react'
import './Home.css'
import { api } from '../../services/api'

interface Props {
  onGoNextrip: () => void
  onGoBookingDate: (code: string, date: string) => void
  onGoNotice: () => void
  onGoCsevice: () => void
  onGoCheckin: () => void
  onGoReservations: () => void
  onGoFlightStatus: () => void
  onGoReviews: () => void
}

interface NoticeItem {
  id: number
  title: string
  created_at: string
}

// 실제 운항편이 있는 날 (오늘 ~ D+6) · min_price는 실시세가 있을 때만 값이 있다
interface DayFare {
  date: string
  min_price: number | null
  flights: number
  price_updated_at: string | null
}

// 최저가 그래프에 보여줄 노선 (도착 코드는 항공편 데이터와 같은 값)
const FARE_ROUTES = [
  { code: 'NRT', label: '인천 - 도쿄' },
  { code: 'KIX', label: '인천 - 오사카' },
  { code: 'BKK', label: '인천 - 방콕' },
]

const won = (n: number) => `₩${Math.round(n).toLocaleString('ko-KR')}`
const shortDate = (iso: string) => {
  const [, m, d] = iso.split('-')
  return `${Number(m)}/${Number(d)}`
}
// 실시세 조회 시각 '12/21 18:17'
const fetchedAt = (iso: string) => {
  const d = new Date(iso)
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}
const longDate = (iso: string) => {
  const [, m, d] = iso.split('-')
  return `${Number(m)}월 ${Number(d)}일`
}

function LowestFares({ onPick }: { onPick: (code: string, date: string) => void }) {
  const [route, setRoute] = useState(FARE_ROUTES[0].code)
  // 응답을 노선 코드와 같이 저장해서 탭을 바꾸면 바로 로딩 상태가 된다
  const [result, setResult] = useState<{ route: string; fares: DayFare[]; failed: boolean } | null>(null)

  useEffect(() => {
    let alive = true
    api.get<DayFare[]>(`/flights/lowest-fares?from_code=ICN&to_code=${route}`)
      .then(d => { if (alive) setResult({ route, fares: d, failed: false }) })
      .catch(() => { if (alive) setResult({ route, fares: [], failed: true }) })
    return () => { alive = false }
  }, [route])

  const fares = result?.route === route ? result.fares : null
  const failed = result?.route === route && result.failed

  const { min, max, minDate } = useMemo(() => {
    const priced = (fares ?? []).filter((f): f is DayFare & { min_price: number } => f.min_price !== null)
    if (priced.length === 0) return { min: 0, max: 0, minDate: '' }
    let lo = priced[0]
    for (const f of priced) if (f.min_price < lo.min_price) lo = f
    return { min: lo.min_price, max: Math.max(...priced.map(f => f.min_price)), minDate: lo.date }
  }, [fares])

  // 가장 싼 날 30% · 가장 비싼 날 100% 높이
  const height = (p: number) => (max === min ? 70 : 30 + ((p - min) / (max - min)) * 70)

  return (
    <section className="hm-sec">
      <div className="hm-head">
        <h2>최저가로 떠나는 여행</h2>
        <span>1인 편도 · 이코노미 · 오늘부터 6일 뒤까지 실제 운항편 · 실시세</span>
      </div>
      <div className="hm-route-tabs" role="tablist">
        {FARE_ROUTES.map(r => (
          <button
            key={r.code}
            role="tab"
            aria-selected={route === r.code}
            className={route === r.code ? 'active' : ''}
            onClick={() => setRoute(r.code)}
          >
            {r.label}
          </button>
        ))}
      </div>

      {fares === null ? (
        <div className="hm-bars" aria-busy="true">
          {Array.from({ length: 7 }, (_, i) => (
            <span key={i} className="hm-bar-col"><i className="hm-bar skeleton" style={{ height: `${40 + ((i * 37) % 50)}%` }} /></span>
          ))}
        </div>
      ) : fares.length === 0 ? (
        <p className="hm-empty">
          {failed ? '운임을 불러오지 못했어요. 잠시 후 다시 시도해 주세요.' : '이번 주에는 이 노선의 실제 운항편이 없어요.'}
        </p>
      ) : (
        <div className="hm-bars">
          {fares.map(f => {
            if (f.min_price === null) {
              // 운항편은 있지만 실시세 조회에서 우리 편 가격이 안 나온 날
              return (
                <span key={f.date} className="hm-bar-col">
                  <button
                    className="hm-bar unpriced"
                    onClick={() => onPick(route, f.date)}
                    aria-label={`${longDate(f.date)} 운항편 ${f.flights}편 · 실시세 없음 · 항공편 검색`}
                    title={`${longDate(f.date)} 운항편 ${f.flights}편 · 실시세 없음`}
                  >
                    시세<br />없음
                  </button>
                  <small>{shortDate(f.date)}</small>
                </span>
              )
            }
            const isMin = f.date === minDate
            return (
              <span key={f.date} className="hm-bar-col">
                {isMin && <em className="hm-bar-tip">최저 {won(f.min_price)}</em>}
                <button
                  className={`hm-bar ${isMin ? 'min' : ''}`}
                  style={{ height: `${height(f.min_price)}%` }}
                  onClick={() => onPick(route, f.date)}
                  aria-label={`${longDate(f.date)} 최저 ${won(f.min_price)} 항공편 검색`}
                  title={`${longDate(f.date)} ${won(f.min_price)} · 운항편 ${f.flights}편${f.price_updated_at ? ` · ${fetchedAt(f.price_updated_at)} 조회` : ''}`}
                />
                <small>{shortDate(f.date)}</small>
              </span>
            )
          })}
        </div>
      )}
      <p className="hm-note"><Info size={14} /> 운항편: 한국공항공사 · 인천국제공항공사 / 운임: SerpApi Google Flights 실시세(날짜별로 처음 수집할 때 조회) · 막대를 누르면 그날 항공편을 검색해요</p>
    </section>
  )
}

export default function Home({
  onGoNextrip, onGoBookingDate, onGoNotice, onGoCsevice,
  onGoCheckin, onGoReservations, onGoFlightStatus, onGoReviews,
}: Props) {
  const [notices, setNotices] = useState<NoticeItem[] | null>(null)

  useEffect(() => {
    api.get<NoticeItem[]>('/notices')
      .then(d => setNotices(d.slice(0, 4)))
      .catch(() => setNotices([]))
  }, [])

  return (
    <div className="home-page">
      <section className="hm-check">
        <div className="hm-check-inner">
          <div className="hm-check-title">
            <b>출발 전 체크!</b>
            <span>공항 가기 전에 끝내 두세요</span>
          </div>
          <button onClick={onGoCheckin}>온라인 체크인<ChevronRight size={16} /></button>
          <button onClick={onGoReservations}>예약 조회<ChevronRight size={16} /></button>
          <button onClick={onGoFlightStatus}>항공편 현황<ChevronRight size={16} /></button>
          <button onClick={onGoNextrip}>짐 리스트<ChevronRight size={16} /></button>
        </div>
      </section>

      <LowestFares onPick={onGoBookingDate} />

      <section className="hm-nextrip">
        <div className="hm-nextrip-inner">
          <div className="hm-nextrip-text">
            <span className="hm-badge">NEXTRIP AI</span>
            <h2>예약한 항공편에 맞춰<br />하루하루 일정을 짜요</h2>
            <p>도착 시각 뒤로 첫날 동선이 시작되고 마지막 날은 출발 시각에 맞춰 공항으로 가요. 마음에 안 드는 장소는 하나씩 교체하고 짐 리스트도 받아요.</p>
            <div className="hm-btns">
              <button className="hm-btn-ink" onClick={onGoNextrip}>AI 여행 계획 시작하기</button>
              <button className="hm-btn-line" onClick={onGoNextrip}>내 일정 보기</button>
            </div>
          </div>
          <ol className="hm-steps" aria-label="NEXTRIP 이용 순서">
            <li><b>1</b><div><strong>항공권 예약</strong><span>예약한 항공편의 도착 · 출발 시각을 가져와요</span></div></li>
            <li><b>2</b><div><strong>여행 스타일 고르기</strong><span>여행 유형과 예산을 고르면 AI가 일자별 일정을 짜요</span></div></li>
            <li><b>3</b><div><strong>장소 교체 · 짐 리스트</strong><span>마음에 안 드는 장소는 바꾸고 짐 리스트도 받아요</span></div></li>
          </ol>
        </div>
      </section>

      <section className="hm-sec hm-info">
        <div>
          <div className="hm-head">
            <h2>알려드립니다</h2>
            <button className="hm-link" onClick={onGoNotice}>목록 보기</button>
          </div>
          <ul className="hm-notices">
            {notices === null
              ? Array.from({ length: 4 }, (_, i) => <li key={i}><i className="skeleton" style={{ width: `${40 + i * 8}%` }} /></li>)
              : notices.length === 0
                ? <li className="hm-empty-row">등록된 공지가 없어요</li>
                : notices.map(n => (
                  <li key={n.id}>
                    <button onClick={onGoNotice}>{n.title}</button>
                    <time>{n.created_at?.slice(0, 10).replaceAll('-', '.')}</time>
                  </li>
                ))}
          </ul>
        </div>
        <div className="hm-ai">
          <b>AI 상담</b>
          <h3>예약 · 환불 · 수하물<br />궁금한 건 바로 물어보세요</h3>
          <p>자주 묻는 질문과 고객센터 내용을 보고 AI가 답해요</p>
          <button onClick={onGoCsevice}>상담 시작하기</button>
        </div>
      </section>

      <footer className="hm-foot">
        <div className="hm-foot-grid">
          <div><b>예약</b><button onClick={() => onGoBookingDate('', '')}>항공권 예매</button><button onClick={onGoReservations}>예약 조회</button><button onClick={onGoCheckin}>체크인</button></div>
          <div><b>여행 준비</b><button onClick={onGoNextrip}>NEXTRIP AI</button><button onClick={onGoFlightStatus}>항공편 현황</button></div>
          <div><b>고객지원</b><button onClick={onGoNotice}>공지/이벤트</button><button onClick={onGoCsevice}>고객센터</button><button onClick={onGoReviews}>이용 후기</button></div>
        </div>
        <div className="hm-foot-bottom">
          <b>CLEARWAY</b>
          <span>포트폴리오 프로젝트 · 실제 항공사가 아니에요</span>
          <span>항공편 데이터: 한국공항공사 · 인천국제공항공사 · SerpApi Google Flights</span>
        </div>
      </footer>
    </div>
  )
}
