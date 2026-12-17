import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../App';

describe('OpsMind AI App Navigation & Theme', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes('/api/health')) {
          return new Response(
            JSON.stringify({
              status: 'healthy',
              app_name: 'OpsMind AI',
              groq_configured: true,
              groq_primary_model: 'openai/gpt-oss-120b',
              groq_fallback_model: 'qwen/qwen3-32b',
              hindsight_configured: true,
              hindsight_connected: true,
              hindsight_bank_id: 'opsmind-incidents',
              hindsight_api_url: 'https://api.hindsight.ai',
              database_connected: true,
            }),
            { status: 200 }
          );
        }
        return new Response(
          JSON.stringify({
            total_incidents: 3,
            active_incidents: 1,
            resolved_incidents: 2,
            failed_incidents: 0,
            recurring_incidents: 2,
            avg_resolution_time_minutes: 12.5,
            successful_resolution_rate: 100,
            ai_recommendations_count: 6,
            hindsight_synced_count: 3,
            severity_distribution: [
              { name: 'critical', value: 2 },
              { name: 'high', value: 1 },
              { name: 'medium', value: 0 },
              { name: 'low', value: 0 },
            ],
            category_distribution: [],
            incident_trends: [],
            recent_activity: [],
          }),
          { status: 200 }
        );
      })
    );
  });

  it('renders dashboard KPIs and toggles light/dark theme', async () => {
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText('Incident Command Dashboard')).toBeInTheDocument();
    });
    expect(screen.getByText('Total Incidents')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();

    const themeBtn = screen.getByRole('button', { name: /Switch to light mode/i });
    await userEvent.click(themeBtn);
    expect(document.documentElement.classList.contains('light')).toBe(true);
  });
});
