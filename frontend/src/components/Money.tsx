import { formatMoney } from '../utils/format'

interface MoneyProps {
  value: string | number
  emphasis?: 'default' | 'strong' | 'positive' | 'negative'
}

export function Money({ value, emphasis = 'default' }: MoneyProps) {
  const numericValue = Number(value)
  const resolvedEmphasis =
    emphasis === 'default' && numericValue < 0 ? 'negative' : emphasis

  return (
    <span className={`money money-${resolvedEmphasis}`}>
      {formatMoney(value)}
    </span>
  )
}
