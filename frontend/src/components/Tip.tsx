import { Tooltip, UnstyledButton } from '@mantine/core'
import { Info } from '@phosphor-icons/react'
import { type ReactElement, type ReactNode, useId } from 'react'
import { createPortal } from 'react-dom'

/** Tooltip a felületterv .tip mintájára (sötét réteg, hajszálkeret, 12,5 px, legfeljebb
 * 270 px széles). Egérre megjelenik; fókuszra és érintésre csak akkor, ha maga a
 * gyermek elem fókuszálható (pl. az InfoTip gombja). Ahol a gyermek nem fókuszálható
 * (a beteglista sorában a link a fókuszálható elem), a hívó az `opened`-del nyitja.
 * A felolvasó nem a tooltipből kapja a tartalmat: a hívó adja meg rejtett szövegként
 * vagy leírásként. */
export function Tip({
  label,
  opened,
  children,
}: {
  label: ReactNode
  /** Ha meg van adva, a tooltip nyitottságát a hívó vezérli (pl. a sor fókusza). */
  opened?: boolean
  children: ReactElement
}) {
  return (
    <Tooltip
      label={label}
      opened={opened}
      multiline
      maw={270}
      events={{ hover: true, focus: true, touch: true }}
      classNames={{ tooltip: 'pulse-tip' }}
      openDelay={150}
    >
      {children}
    </Tooltip>
  )
}

/** Kis „i” jel egy rövid, hétköznapi magyarázattal. A gomb neve a rövid kérdés
 * (`label`); a magyarázat (`text`) a tooltipben látszik, a felolvasó leírásként kapja
 * (aria-describedby). A leírás elemét a dokumentum végére tesszük (portál), hogy a
 * környező szöveg (pl. egy felirat) tartalma ne változzon meg. */
export function InfoTip({ label, text }: { label: string; text: string }) {
  const id = useId()
  return (
    <>
      <Tip label={text}>
        <UnstyledButton className="pulse-info" aria-label={label} aria-describedby={id}>
          <Info size={16} weight="bold" aria-hidden="true" />
        </UnstyledButton>
      </Tip>
      {createPortal(
        <span id={id} hidden>
          {text}
        </span>,
        document.body,
      )}
    </>
  )
}
