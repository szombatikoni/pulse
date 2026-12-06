import { Loader, Text } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { type ReactNode, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { apiGet } from '../../../api/client'
import { isCurrent, type Measurement } from '../../../api/measurements'
import type { Alert } from '../../../api/patients'
import type { Submission } from '../../../api/questionnaires'
import type { Rule } from '../../../api/rules'
import { StatusIcon } from '../../../components/StatusLabel'
import { formatDateTime, formatRelative } from '../../../format'
import '../patientDetail.css'
import {
  BpChart,
  type BpPoint,
  LineChart,
  type LinePoint,
  ScoreChart,
  type ScorePoint,
} from './charts'
import {
  BAND_STATUS,
  chartWindow,
  daysAgo,
  fmtDay,
  fmtNum,
  overKind,
  type Threshold,
  thresholdGroups,
} from './scale'

const PERIODS = [14, 30, 90]

/** A grafikonhoz a teljes, 90 napot lefedő sor kell; a lista 50 mérést kér, ez 500-at
 * (a végpont felső határa). Az előtag miatt a mérés mentése ezt is frissíti. */
function useMeasurementSeries(patientId: string) {
  return useQuery({
    queryKey: ['patients', patientId, 'measurements', 'series'],
    queryFn: () => apiGet<Measurement[]>(`/patients/${patientId}/measurements?limit=500`),
  })
}

/** A méréstípus határai a beteg aktív szabályainak aktuális verziójából (M3, A8): a
 * vonal akkor is látszik, ha a szabály még nem riasztott. Határa csak a küszöb- és az
 * időablakos szabálynak van (limits); a kérdőív- és az elmaradtadat-szabály nem rajzol.
 * Azonos összetevőn és értéken a súlyos szín győz. A régebbi verzió szerint keletkezett
 * riasztás magyarázatát a riasztáskártya adja, a vonal mindig a mostani határ. */
function thresholdsFor(rules: Rule[], typeCode: string): Threshold[] {
  const out = new Map<string, Threshold>()
  for (const rule of rules) {
    const version = rule.current
    if (!rule.is_active || version.params.measurement_type !== typeCode) continue
    const kind = version.severity === 'severe' ? 'sev' : 'mod'
    for (const [component, limit] of Object.entries(version.params.limits ?? {})) {
      for (const bound of ['max', 'min'] as const) {
        const value = limit[bound]
        if (value === undefined) continue
        const key = `${component}-${bound}-${value}`
        if (!out.has(key) || kind === 'sev') out.set(key, { value, component, bound, kind })
      }
    }
  }
  return [...out.values()]
}

function Seg<T extends string | number>({
  label,
  options,
  value,
  onChange,
}: {
  label: string
  options: [T, string][]
  value: T
  onChange: (v: T) => void
}) {
  return (
    <div className="pd-seg" role="group" aria-label={label}>
      {options.map(([v, l]) => (
        <button key={v} type="button" aria-pressed={v === value} onClick={() => onChange(v)}>
          {l}
        </button>
      ))}
    </div>
  )
}

/** Vonal ponttal: a vérnyomás két vonalának jele a jelmagyarázatban. */
const LegendLine = ({ color }: { color: string }) => (
  <svg width="22" height="10" viewBox="0 0 22 10" aria-hidden="true">
    <path d="M1 5h20" stroke={color} strokeWidth="2" strokeLinecap="round" />
    <circle cx="11" cy="5" r="3.5" fill={color} />
  </svg>
)
const LegendDash = ({ color }: { color: string }) => (
  <svg width="18" height="6" viewBox="0 0 18 6" aria-hidden="true">
    <path d="M0 3h5M8 3h5M16 3h2" stroke={color} strokeWidth="1.6" />
  </svg>
)
const LegendRing = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
    <circle cx="7" cy="7" r="5.5" fill="none" stroke="var(--pulse-ink-1)" strokeWidth="1.5" />
  </svg>
)

const Empty = ({ children }: { children: ReactNode }) => (
  <div className="pd-chart-empty">{children}</div>
)

const valueOf = (m: Measurement, component = 'value') =>
  (m.values.find((v) => v.component === component) ?? m.values[0])?.value ?? 0

/** Mérések grafikonon vagy táblázatban (felületterv: measurementsSection). Az
 * orvos a határvonalakat (a szabályokból), a riasztást kiváltó méréseket (a
 * riasztásokból) és a kérdőív-pontszámot is látja; a beteg csak a saját görbéit,
 * értékelés nélkül (A8 D1). A `rulesError`: a szabálylista nem töltődött be, ezt a
 * grafikon jelzi, nem rajzol csendben határ nélkül. */
export function MeasurementCharts({
  patientId,
  doctor = false,
  alerts = [],
  rules = [],
  rulesError = false,
  submissions = [],
}: {
  patientId: string
  doctor?: boolean
  alerts?: Alert[]
  rules?: Rule[]
  rulesError?: boolean
  submissions?: Submission[]
}) {
  const { t } = useTranslation()
  const series = useMeasurementSeries(patientId)
  const [days, setDays] = useState(30)
  const [mode, setMode] = useState<'chart' | 'table'>('chart')
  const now = new Date()
  const table = mode === 'table'

  const head = (
    <div className="pd-sec-head">
      <h2 className="pd-h-sec">
        {doctor ? t('doctor.measurementsTitle') : t('measurements.charts.mine')}
      </h2>
      <div className="pd-filters">
        <Seg
          label={t('measurements.charts.period')}
          options={PERIODS.map((d) => [d, t('measurements.charts.days', { count: d })])}
          value={days}
          onChange={setDays}
        />
        <Seg
          label={t('measurements.charts.view')}
          options={[
            ['chart', t('measurements.charts.chart')],
            ['table', t('measurements.charts.table')],
          ]}
          value={mode}
          onChange={setMode}
        />
      </div>
    </div>
  )

  if (series.isPending)
    return (
      <section className="pd-sec">
        {head}
        <Loader size="sm" />
      </section>
    )
  if (series.isError)
    return (
      <section className="pd-sec">
        {head}
        <Text c="red">{t('errors.unavailable')}</Text>
      </section>
    )

  // A végpont a legújabbat adja elöl; a grafikon időrendben rajzol. A felülírt
  // (javított) mérés csak a táblázatban marad, jelölve; a görbe és a legutóbbi érték
  // csak az érvényeseket mutatja (M3, A7).
  const all = [...series.data].reverse()
  const ofType = (code: string) => all.filter((m) => m.type_code === code)
  const inRange = <P extends { t: Date }>(arr: P[]) => arr.filter((p) => daysAgo(p.t, now) < days)
  const current = <P extends { superseded?: boolean }>(arr: P[]) => arr.filter((p) => !p.superseded)

  // A „kiváltó adat javítva” esemény nem kiértékelés: a mérései nem riasztást kiváltók.
  const flagged = new Set(
    alerts.flatMap((a) =>
      a.events
        .filter((e) => e.event_type !== 'trigger_corrected')
        .flatMap((e) => e.triggers.flatMap((tr) => (tr.measurement ? [tr.measurement.id] : []))),
    ),
  )
  const bpThr = doctor ? thresholdsFor(rules, 'blood_pressure') : []
  const groups = thresholdGroups(bpThr)

  const bpAll: BpPoint[] = ofType('blood_pressure').map((m) => ({
    id: m.id,
    t: new Date(m.measured_at),
    sys: valueOf(m, 'systolic'),
    dia: valueOf(m, 'diastolic'),
    trig: flagged.has(m.id),
    superseded: !isCurrent(m),
  }))
  const lineOf = (code: string): LinePoint[] =>
    ofType(code).map((m) => ({
      id: m.id,
      t: new Date(m.measured_at),
      v: valueOf(m),
      superseded: !isCurrent(m),
    }))

  if (all.length === 0) {
    return (
      <section className="pd-sec">
        {head}
        <div className="pd-card">
          <Empty>{t('measurements.charts.noneYet')}</Empty>
        </div>
      </section>
    )
  }

  const bp = inRange(bpAll)
  const bpCurrent = current(bpAll)
  const lastBP = bpCurrent[bpCurrent.length - 1]
  const mmHg = t('units.mmHg')
  // A grafikon akadálymentes neve azt az időszakot mondja, amelyet ténylegesen rajzol:
  // ha minden pont egy napra esik, a grafikon a köré eső 7 napot mutatja (chartWindow).
  const rangeLabel = (title: string, points: { t: Date }[]) => {
    const times = inRange(points).map((p) => p.t)
    const win = chartWindow(times, days, now)
    return win.days === days
      ? t('measurements.charts.rangeLabel', { title, count: days })
      : t('measurements.charts.rangeLabelDay', { title, count: win.days, date: fmtDay(times[0]) })
  }
  const bpBody = !bp.length ? (
    <Empty>{t('measurements.charts.noBp')}</Empty>
  ) : table ? (
    <BpTable points={bp} thresholds={bpThr} doctor={doctor} />
  ) : (
    <BpChart
      points={bpCurrent}
      thresholds={bpThr}
      doctor={doctor}
      days={days}
      height={270}
      label={rangeLabel(t('measurementTypes.blood_pressure'), bpCurrent)}
      now={now}
    />
  )

  const multiples: ReactNode[] = []
  const lineCard = (code: string, unitCode: string, dec: number, gap: number, always: boolean) => {
    const withSuperseded = lineOf(code)
    const full = current(withSuperseded)
    // Az orvos a fő típusokat üresen is látja; a beteg csak azt, amiből van mérése.
    if (!(always && doctor) && !full.length) return
    const pts = inRange(withSuperseded)
    const last = full[full.length - 1]
    const unit = t(`units.${unitCode}`)
    const title = t(`measurementTypes.${code}`)
    const thr = doctor
      ? thresholdsFor(rules, code).map((th) => ({ ...th, component: 'value' }))
      : []
    multiples.push(
      <div className="pd-card" key={code}>
        <div className="pd-mult-head">
          <h3 className="pd-h-card">{title}</h3>
          {last && (
            <span className="v">
              {fmtNum(last.v, dec)} <small>{unit}</small>
            </span>
          )}
        </div>
        {!pts.length ? (
          <Empty>{t('measurements.charts.noneInRange')}</Empty>
        ) : table ? (
          <LineTable points={pts} unit={unit} dec={dec} />
        ) : (
          <LineChart
            points={full}
            unit={unit}
            dec={dec}
            gap={gap}
            thresholds={thr}
            days={days}
            height={150}
            label={rangeLabel(title, full)}
            now={now}
          />
        )}
      </div>,
    )
  }
  lineCard('heart_rate', 'perMin', 0, 3, true)
  lineCard('body_weight', 'kg', 1, 10, true)
  lineCard('blood_glucose', 'mmolL', 1, 3, false)

  if (doctor) {
    // Kérdőívenként egy kis grafikon (a demóban egy: Közérzet).
    const byCode = new Map<string, Submission[]>()
    for (const s of submissions)
      byCode.set(s.questionnaire_code, [...(byCode.get(s.questionnaire_code) ?? []), s])
    for (const [code, list] of byCode) {
      const full: ScorePoint[] = [...list].reverse().map((s) => ({
        id: s.id,
        t: new Date(s.submitted_at),
        score: s.total_score,
        max: s.max_score,
        band: s.band,
      }))
      const pts = inRange(full)
      const last = full[full.length - 1]
      const title = list[0].questionnaire_name
      multiples.push(
        <div className="pd-card" key={`q-${code}`}>
          <div className="pd-mult-head">
            <h3 className="pd-h-card">{title}</h3>
            {last && (
              <span className="v">
                {last.score}
                <small>{t('doctor.alert.points', { max: last.max })}</small>
              </span>
            )}
          </div>
          {!pts.length ? (
            <Empty>{t('measurements.charts.noSubmissionInRange')}</Empty>
          ) : table ? (
            <ScoreTable points={[...pts].reverse()} />
          ) : (
            <ScoreChart
              points={full}
              days={days}
              height={150}
              label={rangeLabel(title, full)}
              now={now}
            />
          )}
        </div>,
      )
    }
  }

  return (
    <section className="pd-sec" aria-label={t('doctor.measurementsTitle')}>
      {head}
      <div className="pd-card pd-chart-card">
        <div className="pd-card-head">
          <div className="left">
            <h3 className="pd-h-card">{t('measurementTypes.blood_pressure')}</h3>
            <span className="pd-meta">
              {mmHg} · {t('measurements.charts.countInRange', { count: current(bp).length })}
            </span>
          </div>
          {lastBP && (
            <div className="pd-mult-head">
              <span className="v">
                {lastBP.sys}/{lastBP.dia}
                <small>
                  {mmHg}, {formatRelative(t, lastBP.t.toISOString())}
                </small>
              </span>
            </div>
          )}
        </div>
        {!table && bp.length > 0 && (
          <div className="pd-legend">
            <span className="k">
              <LegendLine color="var(--pulse-ink-1)" />
              {t('measurements.charts.systolicLine')}
            </span>
            <span className="k">
              <LegendLine color="var(--pulse-ink-3)" />
              {t('measurements.charts.diastolicLine')}
            </span>
            {groups.mod && (
              <span className="k">
                <LegendDash color="var(--pulse-warn)" />
                {t('measurements.charts.modLimit', { value: groups.mod })}
              </span>
            )}
            {groups.sev && (
              <span className="k">
                <LegendDash color="var(--pulse-severe)" />
                {t('measurements.charts.sevLimit', { value: groups.sev })}
              </span>
            )}
            {doctor && bp.some((p) => p.trig && !p.superseded) && (
              <span className="k">
                <LegendRing />
                {t('doctor.flagged')}
              </span>
            )}
          </div>
        )}
        {/* Ha a szabálylista nem jött meg, a hiányzó vonal nem „nincs határ”-t jelent. */}
        {doctor && rulesError && (
          <span className="pd-err" role="alert">
            <StatusIcon status="severe" size={14} />
            {t('measurements.charts.limitsUnavailable')}
          </span>
        )}
        {bpBody}
      </div>
      <div className={multiples.length === 2 ? 'pd-multiples two' : 'pd-multiples'}>
        {multiples}
      </div>
    </section>
  )
}

/** A felülírt (javított) mérés jelölése a táblázatban, a betegoldali naplóval azonos
 * módon: „javítva” címke, áthúzott érték, szürke sor (M3, A7). */
function SupersededTag({ point }: { point: { superseded?: boolean } }) {
  const { t } = useTranslation()
  return point.superseded ? <span className="pulse-tag">{t('measurements.corrected')}</span> : null
}

function Struck({ point, children }: { point: { superseded?: boolean }; children: ReactNode }) {
  return point.superseded ? <s>{children}</s> : <>{children}</>
}

function BpTable({
  points,
  thresholds,
  doctor,
}: {
  points: BpPoint[]
  thresholds: Threshold[]
  doctor: boolean
}) {
  const { t } = useTranslation()
  return (
    <div className="pd-tbl-wrap">
      <table className="pd-tbl">
        <thead>
          <tr>
            <th>{t('measurements.charts.time')}</th>
            <th className="n">{t('components.systolic')}</th>
            <th className="n">{t('components.diastolic')}</th>
            {doctor && <th>{t('measurements.charts.note')}</th>}
          </tr>
        </thead>
        <tbody>
          {[...points].reverse().map((p) => {
            const sys = thresholds.length && !p.superseded ? overKindOf(thresholds, p) : ''
            return (
              <tr key={p.id} className={p.superseded ? 'superseded' : undefined}>
                <td>
                  {formatDateTime(p.t.toISOString())}
                  <SupersededTag point={p} />
                </td>
                <td className="n strong">
                  <Struck point={p}>{p.sys}</Struck>
                </td>
                <td className="n strong">
                  <Struck point={p}>{p.dia}</Struck>
                </td>
                {doctor && (
                  <td>
                    {sys && (
                      <span className="pd-flag">
                        <StatusIcon status={sys === 'sev' ? 'severe' : 'attention'} size={14} />
                        {t(
                          sys === 'sev'
                            ? 'measurements.charts.flagSevere'
                            : 'measurements.charts.flagLimit',
                        )}
                      </span>
                    )}
                    {p.trig && !p.superseded && (
                      <span className="pd-muted"> · {t('measurements.charts.flagAlert')}</span>
                    )}
                  </td>
                )}
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function overKindOf(thresholds: Threshold[], p: BpPoint): 'mod' | 'sev' | '' {
  const sys = overKind(thresholds, 'systolic', p.sys)
  const dia = overKind(thresholds, 'diastolic', p.dia)
  return sys === 'sev' || dia === 'sev' ? 'sev' : sys || dia
}

function LineTable({ points, unit, dec }: { points: LinePoint[]; unit: string; dec: number }) {
  const { t } = useTranslation()
  return (
    <div className="pd-tbl-wrap">
      <table className="pd-tbl">
        <thead>
          <tr>
            <th>{t('measurements.charts.time')}</th>
            <th className="n">{unit}</th>
          </tr>
        </thead>
        <tbody>
          {[...points].reverse().map((p) => (
            <tr key={p.id} className={p.superseded ? 'superseded' : undefined}>
              <td>
                {formatDateTime(p.t.toISOString())}
                <SupersededTag point={p} />
              </td>
              <td className="n strong">
                <Struck point={p}>{fmtNum(p.v, dec)}</Struck>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function ScoreTable({ points }: { points: ScorePoint[] }) {
  const { t } = useTranslation()
  return (
    <div className="pd-tbl-wrap">
      <table className="pd-tbl">
        <thead>
          <tr>
            <th>{t('questionnaires.columns.time')}</th>
            <th className="n">{t('measurements.charts.points')}</th>
            <th>{t('questionnaires.columns.band')}</th>
          </tr>
        </thead>
        <tbody>
          {points.map((p) => (
            <tr key={p.id}>
              <td>{formatDateTime(p.t.toISOString())}</td>
              <td className="n strong">
                {p.score}/{p.max}
              </td>
              <td>
                <span className="pd-flag">
                  <StatusIcon status={BAND_STATUS[p.band] ?? 'ok'} size={14} />
                  {t(`questionnaires.bands.${p.band}`, { defaultValue: p.band })}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
