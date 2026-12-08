import { Bell } from '@phosphor-icons/react'
import { useTranslation } from 'react-i18next'

import { StatusIcon } from '../../../components/StatusLabel'
import { ChartShell, ThresholdLines, XAxis, YGrid } from './chartKit'
import {
  BAND_STATUS,
  chartWindow,
  daysAgo,
  fmtDayLong,
  fmtNum,
  lin,
  type Margin,
  nice,
  overKind,
  sevLabelIndex,
  splitSegments,
  type Threshold,
  thresholdGroups,
  timeFrame,
} from './scale'

/** A `superseded` a felülírt (javított) mérés: csak a táblázat mutatja, jelölve (A7). */
export type BpPoint = {
  id: string
  t: Date
  sys: number
  dia: number
  trig: boolean
  superseded?: boolean
}
export type LinePoint = { id: string; t: Date; v: number; superseded?: boolean }
export type ScorePoint = { id: string; t: Date; score: number; max: number; band: string }

/** A vérnyomásvonal ennyi nap szünet fölött megszakad (mint a pulzusé). */
const BP_GAP_DAYS = 3

/** SVG-útvonal a pontokon át („M x,y L x,y …”). */
const pathOf = (xs: number[], ys: number[]) =>
  xs.map((x, i) => `${i ? 'L' : 'M'}${x.toFixed(1)},${ys[i].toFixed(1)}`).join('')

/** Vérnyomás két vonalként (felületterv, 2026-12, a „súlyzó” helyett): a szisztolés
 * és a diasztolés külön vonal egy közös tengelyen, minden mérésnél ponttal. A határ
 * fölötti pont a státusz színét kapja és nagyobb. A súlyos mérések közül egyetlen
 * kap értékfeliratot a pont fölött („182/104”): a legnagyobb szisztolés értékű,
 * amelynél a szisztolés lépte át a súlyos határt, ilyen híján a legnagyobb diasztolés
 * értékű, egyezésnél a legutóbbi (lásd sevLabelIndex). A riasztást kiváltó mérés
 * gyűrűt kap. A gyűrű csak az orvosnál, de a határvonalaktól függetlenül látszik: azok
 * a szabálylistából külön töltődnek (M3, A8). Hosszabb adathiánynál a vonal megszakad. */
export function BpChart({
  points,
  thresholds,
  doctor,
  days,
  height,
  label,
  now,
}: {
  points: BpPoint[]
  thresholds: Threshold[]
  doctor: boolean
  days: number
  height: number
  label: string
  now: Date
}) {
  const { t } = useTranslation()
  const groups = thresholdGroups(thresholds)
  const unit = t('units.mmHg')
  const pts = points.filter((p) => daysAgo(p.t, now) < days)
  const kinds = pts.map((p) => ({
    sys: overKind(thresholds, 'systolic', p.sys),
    dia: overKind(thresholds, 'diastolic', p.dia),
  }))
  const sevAt = kinds.map((k) => k.sys === 'sev' || k.dia === 'sev')
  const labelAt = sevLabelIndex(pts, kinds)
  // A súlyos érték felirata a pont fölött: ehhez felül több hely kell.
  const m: Margin = {
    l: 36,
    r: thresholds.length ? 40 : 24,
    t: labelAt >= 0 ? 24 : 10,
    b: 26,
  }

  return (
    <ChartShell
      height={height}
      label={label}
      margin={m}
      draw={(w) => {
        const win = chartWindow(
          pts.map((p) => p.t),
          days,
          now,
        )
        const f = timeFrame(w, win.days, m, win.now)
        const vals = pts.flatMap((p) => [p.sys, p.dia])
        const tv = thresholds.map((th) => th.value)
        const nk = nice(Math.min(...vals, ...tv) - 8, Math.max(...vals, ...tv) + 8, 5)
        const y = lin(nk.lo, nk.hi, height - m.b, m.t)
        const r = Math.max(2.6, Math.min(4, f.dw * 0.3))
        const lines = thresholds.map((th) => ({
          value: th.value,
          kind: th.kind,
          label: fmtNum(th.value),
        }))
        const segs = splitSegments(pts, BP_GAP_DAYS, now)
        const X = (p: BpPoint) => f.xt(p.t)
        return {
          grid: (
            <>
              <YGrid ticks={nk.ticks} y={y} f={f} />
              <XAxis f={f} h={height} now={win.now} anchor={win.anchor} today={now} />
              <ThresholdLines thresholds={lines} y={y} f={f} />
            </>
          ),
          marks: (hot) => (
            <>
              {segs
                .filter((s) => s.length > 1)
                .map((s) => (
                  <g key={s[0].id}>
                    <path
                      className="line bp-dia"
                      d={pathOf(
                        s.map(X),
                        s.map((p) => y(p.dia)),
                      )}
                    />
                    <path
                      className="line bp-sys"
                      d={pathOf(
                        s.map(X),
                        s.map((p) => y(p.sys)),
                      )}
                    />
                  </g>
                ))}
              {pts.map((p, i) => {
                const cx = X(p).toFixed(1)
                const { sys: cs, dia: cd } = kinds[i]
                const h = hot === i ? ' is-hot' : ''
                return (
                  <g key={p.id}>
                    <circle
                      className={`dot dia ${cd}${h}`}
                      cx={cx}
                      cy={y(p.dia).toFixed(1)}
                      r={cd ? r + 1 : r}
                    />
                    <circle
                      className={`dot sys ${cs}${h}`}
                      cx={cx}
                      cy={y(p.sys).toFixed(1)}
                      r={cs ? r + 1 : r}
                    />
                    {p.trig && doctor && (
                      <circle className="trig" cx={cx} cy={y(p.sys).toFixed(1)} r={r + 4.5} />
                    )}
                  </g>
                )
              })}
              {/* Egyetlen értékfelirat, a többi pont után, hogy semmi ne takarja. */}
              {labelAt >= 0 &&
                (() => {
                  const p = pts[labelAt]
                  return (
                    <text
                      className="vl"
                      x={X(p).toFixed(1)}
                      y={(y(p.sys) - r - (p.trig && doctor ? 10 : 7)).toFixed(1)}
                      textAnchor="middle"
                    >
                      {p.sys}/{p.dia}
                    </text>
                  )
                })()}
            </>
          ),
          xs: pts.map((p) => f.xt(p.t)),
          ys: pts.map((p) => y(p.sys)),
          tip: (i) => {
            const p = pts[i]
            // Ugyanaz a döntés, mint a pont színénél és a felirata: súlyos, ha bármelyik
            // összetevő a súlyos határ fölött van (a felirat a súlyos határokat mind
            // felsorolja, pl. „180/110”, így diasztolés átlépésnél is igaz).
            const sev = sevAt[i]
            const mod = !sev && (kinds[i].sys !== '' || kinds[i].dia !== '')
            return (
              <>
                <span className="tl">{fmtDayLong(p.t)}</span>
                <span className="tv">
                  {p.sys}/{p.dia} <small>{unit}</small>
                </span>
                {sev && (
                  <span className="tf">
                    <StatusIcon status="severe" size={14} />
                    {t('measurements.charts.overSevere', { value: groups.sev })}
                  </span>
                )}
                {mod && (
                  <span className="tf">
                    <StatusIcon status="attention" size={14} />
                    {t('measurements.charts.overLimit', { value: groups.mod || groups.sev })}
                  </span>
                )}
                {p.trig && doctor && (
                  <span className="tf">
                    <Bell size={14} weight="bold" />
                    {t('doctor.flagged')}
                  </span>
                )}
              </>
            )
          },
        }
      }}
    />
  )
}

/** Egyértékű mérés (pulzus, testsúly, vércukor) vonalként. A vonal megszakad, ha
 * két mérés között a megszokottnál nagyobb a szünet; terület nincs, mert a tengely
 * nem nulláról indul, és a kitöltés nagyságot sugallna. */
export function LineChart({
  points,
  unit,
  dec,
  gap,
  thresholds,
  days,
  height,
  label,
  now,
}: {
  points: LinePoint[]
  unit: string
  dec: number
  gap: number
  thresholds: Threshold[]
  days: number
  height: number
  label: string
  now: Date
}) {
  const m: Margin = { l: 34, r: 40, t: 12, b: 26 }
  return (
    <ChartShell
      height={height}
      label={label}
      margin={m}
      draw={(w) => {
        const pts = points.filter((p) => daysAgo(p.t, now) < days)
        const win = chartWindow(
          pts.map((p) => p.t),
          days,
          now,
        )
        const f = timeFrame(w, win.days, m, win.now)
        const vs = [...pts.map((p) => p.v), ...thresholds.map((th) => th.value)]
        const span = Math.max(...vs) - Math.min(...vs)
        const pad = Math.max(span * 0.3, dec ? 1 : 4)
        const nk = nice(Math.min(...vs) - pad, Math.max(...vs) + pad, 3)
        const y = lin(nk.lo, nk.hi, height - m.b, m.t)
        const segs = splitSegments(pts, gap, now)
        const dots = gap > 3
        const last = pts[pts.length - 1]
        const lines = thresholds.map((th) => ({
          value: th.value,
          kind: th.kind,
          label: fmtNum(th.value),
        }))
        return {
          grid: (
            <>
              <YGrid
                ticks={nk.ticks}
                y={y}
                f={f}
                fmt={(v) => fmtNum(v, Number.isInteger(v) ? 0 : 1)}
              />
              <XAxis f={f} h={height} now={win.now} anchor={win.anchor} today={now} />
              <ThresholdLines thresholds={lines} y={y} f={f} />
            </>
          ),
          marks: (hot) => (
            <>
              {segs.map((s) => (
                <g key={s[0].id}>
                  {s.length > 1 && (
                    <path
                      className="line"
                      d={s
                        .map(
                          (p, i) => `${i ? 'L' : 'M'}${f.xt(p.t).toFixed(1)},${y(p.v).toFixed(1)}`,
                        )
                        .join('')}
                    />
                  )}
                  {(s.length === 1 || dots) &&
                    s.map((p) => (
                      <circle
                        key={p.id}
                        className={`dot pt ${overKind(thresholds, 'value', p.v)}`}
                        cx={f.xt(p.t).toFixed(1)}
                        cy={y(p.v).toFixed(1)}
                        r={3.5}
                      />
                    ))}
                </g>
              ))}
              {hot !== null && hot !== pts.length - 1 && (
                <circle
                  className="dot pt is-hot"
                  cx={f.xt(pts[hot].t).toFixed(1)}
                  cy={y(pts[hot].v).toFixed(1)}
                  r={4}
                />
              )}
              {last && (
                <>
                  <circle
                    className={hot === pts.length - 1 ? 'end is-hot' : 'end'}
                    cx={f.xt(last.t).toFixed(1)}
                    cy={y(last.v).toFixed(1)}
                    r={4.5}
                  />
                  <text
                    className="endl"
                    x={(f.xt(last.t) + 9).toFixed(1)}
                    y={(y(last.v) + 4).toFixed(1)}
                  >
                    {fmtNum(last.v, dec)}
                  </text>
                </>
              )}
            </>
          ),
          xs: pts.map((p) => f.xt(p.t)),
          ys: pts.map((p) => y(p.v)),
          tip: (i) => (
            <>
              <span className="tl">{fmtDayLong(pts[i].t)}</span>
              <span className="tv">
                {fmtNum(pts[i].v, dec)} <small>{unit}</small>
              </span>
            </>
          ),
        }
      }}
    />
  )
}

/** Kérdőív-pontszám: a pont a sáv színét kapja (kritikus = Súlyos, figyelmeztető =
 * Figyelem). A sávhatárt a kitöltés nem tartalmazza, ezért vonal nincs. */
export function ScoreChart({
  points,
  days,
  height,
  label,
  now,
}: {
  points: ScorePoint[]
  days: number
  height: number
  label: string
  now: Date
}) {
  const { t } = useTranslation()
  const m: Margin = { l: 34, r: 40, t: 12, b: 26 }
  return (
    <ChartShell
      height={height}
      label={label}
      margin={m}
      draw={(w) => {
        const pts = points.filter((p) => daysAgo(p.t, now) < days)
        const win = chartWindow(
          pts.map((p) => p.t),
          days,
          now,
        )
        const f = timeFrame(w, win.days, m, win.now)
        const max = Math.max(...pts.map((p) => p.max), 1)
        const nk = nice(0, max, 3)
        const y = lin(0, Math.max(max, nk.hi), height - m.b, m.t)
        const last = pts[pts.length - 1]
        return {
          grid: (
            <>
              <YGrid ticks={nk.ticks.filter((v) => v <= max)} y={y} f={f} />
              <XAxis f={f} h={height} now={win.now} anchor={win.anchor} today={now} />
            </>
          ),
          marks: (hot) => (
            <>
              {pts.length > 1 && (
                <path
                  className="line thin"
                  d={pts
                    .map(
                      (p, i) => `${i ? 'L' : 'M'}${f.xt(p.t).toFixed(1)},${y(p.score).toFixed(1)}`,
                    )
                    .join('')}
                />
              )}
              {pts.map((p, i) => {
                const cls = p.band === 'critical' ? 'sev' : p.band === 'warning' ? 'mod' : 'pt'
                return (
                  <circle
                    key={p.id}
                    className={`dot ${cls}${hot === i ? ' is-hot' : ''}`}
                    cx={f.xt(p.t).toFixed(1)}
                    cy={y(p.score).toFixed(1)}
                    r={4.5}
                  />
                )
              })}
              {last && (
                <text
                  className="endl"
                  x={(f.xt(last.t) + 9).toFixed(1)}
                  y={(y(last.score) + 4).toFixed(1)}
                >
                  {last.score}
                </text>
              )}
            </>
          ),
          xs: pts.map((p) => f.xt(p.t)),
          ys: pts.map((p) => y(p.score)),
          tip: (i) => {
            const p = pts[i]
            return (
              <>
                <span className="tl">{fmtDayLong(p.t)}</span>
                <span className="tv">
                  {p.score}
                  <small>{t('doctor.alert.points', { max: p.max })}</small>
                </span>
                <span className="tf">
                  <StatusIcon status={BAND_STATUS[p.band] ?? 'ok'} size={14} />
                  {t('measurements.charts.band', {
                    band: t(`questionnaires.bands.${p.band}`, { defaultValue: p.band }),
                  })}
                </span>
              </>
            )
          },
        }
      }}
    />
  )
}
