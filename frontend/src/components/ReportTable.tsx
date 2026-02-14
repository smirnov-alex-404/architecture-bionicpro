import React from 'react';

interface DailyStat {
  date: string;
  total_events: number;
  avg_signal_strength: number;
  avg_battery_level: number;
  grip_events: number;
  release_events: number;
  rotate_events: number;
  flex_events: number;
  extend_events: number;
}

interface Prosthesis {
  prosthesis_id: string;
  model: string;
}

interface ReportData {
  user_id: string;
  username: string;
  full_name: string;
  email: string;
  prostheses: Prosthesis[];
  daily_stats: DailyStat[];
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
  period: {
    start_date: string;
    end_date: string;
  };
}

interface ReportTableProps {
  data: ReportData | null;
  loading: boolean;
  error: string | null;
}

const ReportTable: React.FC<ReportTableProps> = ({ data, loading, error }) => {
  if (loading) {
    return (
      <div className="flex justify-center items-center p-8">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
        <span className="ml-3 text-gray-600">Generating report...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mt-4">
        <p className="font-bold">Error</p>
        <p>{error}</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="bg-gray-100 border border-gray-400 text-gray-700 px-4 py-3 rounded mt-4">
        <p>No report data available. Click "Generate Report" to load data.</p>
      </div>
    );
  }

  return (
    <div className="mt-8 bg-white rounded-lg shadow-lg overflow-hidden">
      <div className="bg-blue-600 text-white px-6 py-4">
        <h2 className="text-2xl font-bold">Usage Report</h2>
        <p className="text-sm opacity-90">
          Generated: {new Date(data.generated_at).toLocaleString()}
        </p>
      </div>

      <div className="px-6 py-4 bg-gray-50 border-b">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-sm text-gray-600">User</p>
            <p className="font-semibold">{data.full_name} (@{data.username})</p>
          </div>
          <div>
            <p className="text-sm text-gray-600">Email</p>
            <p className="font-semibold">{data.email}</p>
          </div>
          <div>
            <p className="text-sm text-gray-600">Period</p>
            <p className="font-semibold">
              {data.period.start_date} to {data.period.end_date}
            </p>
          </div>
          <div>
            <p className="text-sm text-gray-600">Prostheses</p>
            <p className="font-semibold">
              {data.prostheses.map(p => p.model).join(', ')}
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-4 gap-4 p-6 bg-gray-50 border-b">
        <div className="bg-blue-50 p-4 rounded-lg text-center">
          <p className="text-sm text-gray-600">Total Events</p>
          <p className="text-2xl font-bold text-blue-600">{data.summary.total_events}</p>
        </div>
        <div className="bg-green-50 p-4 rounded-lg text-center">
          <p className="text-sm text-gray-600">Days Active</p>
          <p className="text-2xl font-bold text-green-600">{data.summary.days_active}</p>
        </div>
        <div className="bg-yellow-50 p-4 rounded-lg text-center">
          <p className="text-sm text-gray-600">Avg Events/Day</p>
          <p className="text-2xl font-bold text-yellow-600">{data.summary.avg_events_per_day}</p>
        </div>
        <div className="bg-purple-50 p-4 rounded-lg text-center">
          <p className="text-sm text-gray-600">Avg Battery</p>
          <p className="text-2xl font-bold text-purple-600">{data.summary.avg_battery_level}%</p>
        </div>
      </div>

      <div className="px-6 py-4 bg-white border-b">
        <h3 className="text-lg font-semibold mb-3">Events Breakdown</h3>
        <div className="grid grid-cols-5 gap-2 text-center">
          <div className="bg-gray-50 p-2 rounded">
            <p className="text-xs text-gray-600">Grip</p>
            <p className="font-bold text-blue-600">{data.summary.grip_events}</p>
          </div>
          <div className="bg-gray-50 p-2 rounded">
            <p className="text-xs text-gray-600">Release</p>
            <p className="font-bold text-green-600">{data.summary.release_events}</p>
          </div>
          <div className="bg-gray-50 p-2 rounded">
            <p className="text-xs text-gray-600">Rotate</p>
            <p className="font-bold text-yellow-600">{data.summary.rotate_events}</p>
          </div>
          <div className="bg-gray-50 p-2 rounded">
            <p className="text-xs text-gray-600">Flex</p>
            <p className="font-bold text-purple-600">{data.summary.flex_events}</p>
          </div>
          <div className="bg-gray-50 p-2 rounded">
            <p className="text-xs text-gray-600">Extend</p>
            <p className="font-bold text-red-600">{data.summary.extend_events}</p>
          </div>
        </div>
      </div>

      <div className="px-6 py-4">
        <h3 className="text-lg font-semibold mb-3">Daily Statistics</h3>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Events</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Signal</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Battery</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Grip</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Release</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Rotate</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Flex</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Extend</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {data.daily_stats.map((stat, index) => (
                <tr key={index} className="hover:bg-gray-50">
                  <td className="px-4 py-2 whitespace-nowrap text-sm text-gray-900">{stat.date}</td>
                  <td className="px-4 py-2 whitespace-nowrap text-sm text-right font-medium text-blue-600">{stat.total_events}</td>
                  <td className="px-4 py-2 whitespace-nowrap text-sm text-right">{stat.avg_signal_strength.toFixed(2)}</td>
                  <td className="px-4 py-2 whitespace-nowrap text-sm text-right">{stat.avg_battery_level}%</td>
                  <td className="px-4 py-2 whitespace-nowrap text-sm text-right">{stat.grip_events}</td>
                  <td className="px-4 py-2 whitespace-nowrap text-sm text-right">{stat.release_events}</td>
                  <td className="px-4 py-2 whitespace-nowrap text-sm text-right">{stat.rotate_events}</td>
                  <td className="px-4 py-2 whitespace-nowrap text-sm text-right">{stat.flex_events}</td>
                  <td className="px-4 py-2 whitespace-nowrap text-sm text-right">{stat.extend_events}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default ReportTable;
