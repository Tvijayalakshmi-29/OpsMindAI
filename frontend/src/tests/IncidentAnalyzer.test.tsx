import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { ToastProvider } from '../components/common/ToastProvider';
import { IncidentAnalyzerPage } from '../pages/IncidentAnalyzerPage';

describe('IncidentAnalyzerPage', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes('/api/demo/scenarios')) {
          return new Response(
            JSON.stringify([
              {
                key: 'db_timeout_first',
                step_number: 1,
                title: '[SYNTHETIC DEMO DATA] Incident #1: Pool Timeout',
                service_name: 'checkout-service',
                deployment_version: 'v2.14.0',
                expected_learning_behavior: 'First incident cold start.',
                suggested_confirmed_resolution: 'Increase pool size.',
                logs: 'ERROR HikariPool-1 connection timeout after 30001ms',
                is_synthetic_demo: true,
              },
            ]),
            { status: 200 }
          );
        }
        if (url.includes('/api/incidents/analyze')) {
          return new Response(
            JSON.stringify({
              id: 'INC-20261217-TEST01',
              title: 'HikariPool Exhaustion',
              service_name: 'checkout-service',
              deployment_version: 'v2.14.0',
              raw_logs_sanitized: 'ERROR HikariPool-1 connection timeout after 30001ms',
              error_category: 'Database Connection Pool Exhaustion',
              severity: 'critical',
              ai_diagnosis: 'Pool exhausted due to waiting threads.',
              root_cause: 'Connection pool limit too low.',
              confidence_score: 88,
              confidence_explanation: 'Strong log signature.',
              recommended_steps: [
                {
                  step: 'Increase HikariCP maximumPoolSize.',
                  rationale: 'Prevents thread starvation.',
                  requires_human_approval: true,
                  command_hint: null,
                },
              ],
              similar_incidents: [],
              historical_facts: [],
              new_hypotheses: ['Unclosed DB sessions under load.'],
              actual_resolution: null,
              resolution_status: 'open',
              solution_worked: null,
              engineer_feedback: null,
              hindsight_memory_stored: true,
              hindsight_document_id: 'incident-INC-20261217-TEST01',
              hindsight_error: null,
              model_used: 'openai/gpt-oss-120b',
              is_synthetic_demo: false,
              resolution_time_minutes: null,
              redactions_applied: 0,
              tool_trace: [],
              created_at: new Date().toISOString(),
              resolved_at: null,
            }),
            { status: 200 }
          );
        }
        return new Response(JSON.stringify({}), { status: 200 });
      })
    );
  });

  it('analyzes pasted logs and renders AI diagnosis and feedback form', async () => {
    render(
      <MemoryRouter>
        <ToastProvider>
          <IncidentAnalyzerPage />
        </ToastProvider>
      </MemoryRouter>
    );

    const textarea = screen.getByLabelText(/Application \/ Server Error Logs/i);
    await userEvent.type(textarea, 'ERROR HikariPool-1 connection timeout after 30001ms');

    await userEvent.click(screen.getByRole('button', { name: /Analyze Incident/i }));

    await waitFor(() => {
      expect(screen.getByText('HikariPool Exhaustion')).toBeInTheDocument();
    });
    expect(screen.getByText('Connection pool limit too low.')).toBeInTheDocument();
    expect(screen.getByText(/Confirm Outcome & Retain in Hindsight/i)).toBeInTheDocument();
  });
});
