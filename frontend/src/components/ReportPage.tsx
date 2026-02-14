import React, { useState } from 'react';
import { useKeycloak } from '@react-keycloak/web';
import ReportTable from './ReportTable';

interface ReportData {
  user_id: string;
  username: string;
  full_name: string;
  email: string;
  prostheses: Array<{ prosthesis_id: string; model: string }>;
  daily_stats: Array<{
    date: string;
    total_events: number;
    avg_signal_strength: number;
    avg_battery_level: number;
    grip_events: number;
    release_events: number;
    rotate_events: number;
    flex_events: number;
    extend_events: number;
  }>;
  summary: {
    total_events: number;
    avg_signal_strength: number;
    avg_battery_level: number;
    grip_events: number;
    release_events: number;
    rotate_events: number;
    flex_events: number;
    extend_events: number;
    days_active: number;
    avg_events_per_day: number;
  };
  generated_at: string;
  period: { start_date: string; end_date: string };
}

const ReportPage: React.FC = () => {
  const { keycloak, initialized } = useKeycloak();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reportData, setReportData] = useState<ReportData | null>(null);

  const generateReport = async () => {
    if (!keycloak?.token) {
      setError('Not authenticated');
      return;
    }

    try {
      setLoading(true);
      setError(null);

      const response = await fetch(`${process.env.REACT_APP_API_URL}/reports`, {
        headers: { 'Authorization': `Bearer ${keycloak.token}` }
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || `HTTP error ${response.status}`);
      }

      setReportData(await response.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
      setReportData(null);
    } finally {
      setLoading(false);
    }
  };

  if (!initialized) {
    return <div className="flex justify-center items-center min-h-screen">Loading...</div>;
  }

  if (!keycloak.authenticated) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen bg-gray-100">
        <div className="p-8 bg-white rounded-lg shadow-md text-center">
          <h1 className="text-2xl font-bold mb-6">Usage Reports</h1>
          <p className="mb-4 text-gray-600">Please login to access your reports</p>
          <button
            onClick={() => keycloak.login()}
            className="px-6 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 transition-colors"
          >
            Login
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100 py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="mb-8 flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Usage Reports</h1>
            <p className="text-gray-600">
              Welcome, {keycloak.tokenParsed?.name || keycloak.tokenParsed?.preferred_username}
            </p>
          </div>

          <button
            onClick={generateReport}
            disabled={loading}
            className={`px-6 py-3 bg-blue-500 text-white rounded-md hover:bg-blue-600 transition-colors text-lg font-medium ${
              loading ? 'opacity-50 cursor-not-allowed' : ''
            }`}
          >
            {loading ? 'Generating...' : 'Generate Report'}
          </button>
        </div>

        <ReportTable data={reportData} loading={loading} error={error} />
      </div>
    </div>
  );
};

export default ReportPage;
