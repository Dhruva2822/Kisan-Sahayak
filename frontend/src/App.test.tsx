import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import App from './App';

describe('Kisan Sahayak Frontend', () => {
  it('renders Welcome Invitation with Start button and switches between English and Telugu', () => {
    render(<App />);
    expect(
      screen.getByText(/Practical Digital Support for Every Harvest/i)
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^Start$/i })).toBeInTheDocument();

    const langBtn = screen.getByRole('button', {
      name: /switch language between english and telugu/i,
    });
    fireEvent.click(langBtn);

    expect(
      screen.getByText(/ప్రతి పంటకు నమ్మకమైన డిజిటల్ వ్యవసాయ సహాయం/i)
    ).toBeInTheDocument();

    fireEvent.click(langBtn);
    expect(
      screen.getByText(/Practical Digital Support for Every Harvest/i)
    ).toBeInTheDocument();
  });
});
