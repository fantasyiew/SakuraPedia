import { describe, it, expect } from 'vitest'

describe('Test Setup', () => {
  it('should have vitest globals available', () => {
    expect(describe).toBeDefined()
    expect(it).toBeDefined()
    expect(expect).toBeDefined()
  })

  it('should have jsdom environment', () => {
    expect(window).toBeDefined()
    expect(document).toBeDefined()
  })

  it('should have @testing-library/jest-dom matchers', () => {
    const element = document.createElement('div')
    element.textContent = 'Hello World'
    document.body.appendChild(element)
    
    expect(element).toBeInTheDocument()
    expect(element).toHaveTextContent('Hello World')
  })
})
