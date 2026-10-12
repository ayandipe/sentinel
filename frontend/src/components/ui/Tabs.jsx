import { createContext, useContext, useState } from 'react'
import { cn } from '../../lib/utils'

const TabsContext = createContext(null)

export function Tabs({ children, value, onChange, className }) {
  const [activeValue, setActiveValue] = useState(value)

  const handleChange = (value) => {
    setActiveValue(value)
    onChange?.(value)
  }

  return (
    <TabsContext.Provider value={{ activeValue, onChange: handleChange }}>
      <div className={cn('flex flex-col', className)}>{children}</div>
    </TabsContext.Provider>
  )
}

export function TabList({ children, className }) {
  return (
    <div className={cn('flex gap-1 border-b border-gray-200', className)}>
      {children}
    </div>
  )
}

export function Tab({ value, children, className, disabled }) {
  const { activeValue, onChange } = useContext(TabsContext)
  const isActive = activeValue === value

  return (
    <button
      type="button"
      onClick={() => !disabled && onChange(value)}
      disabled={disabled}
      className={cn(
        'px-4 py-2 text-sm font-medium rounded-t-lg transition-colors focus:outline-none focus:ring-2 focus:ring-sentinel-500 focus:border-sentinel-500',
        isActive
          ? 'bg-white border-b-2 border-sentinel-600 text-sentinel-700'
          : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50',
        disabled && 'opacity-50 cursor-not-allowed',
        className
      )}
    >
      {children}
    </button>
  )
}

export function TabPanel({ value, children, className }) {
  const { activeValue } = useContext(TabsContext)
  
  if (activeValue !== value) return null

  return (
    <div className={cn('pt-4', className)}>
      {children}
    </div>
  )
}