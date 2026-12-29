import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type ResourceUsage = {
  name: string;
  cpu: number | null;
  memory: number | null;
};

export default function ResourceChart({ data }: { data: ResourceUsage[] }) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={data} barGap={5} margin={{ top: 8, right: 12, left: -22, bottom: 0 }}>
        <CartesianGrid stroke="#e0e7ed" vertical={false} />
        <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: "#52697b", fontSize: 11 }} />
        <YAxis domain={[0, 100]} axisLine={false} tickLine={false} tick={{ fill: "#718493", fontSize: 10 }} />
        <Tooltip cursor={{ fill: "rgba(75, 99, 220, .08)" }} contentStyle={{ border: "1px solid #e0e5ee", borderRadius: 7, background: "#ffffff", color: "#18243a", fontSize: 12 }} />
        <Bar dataKey="cpu" name="CPU" fill="#536ce5" radius={[3, 3, 0, 0]} maxBarSize={24} />
        <Bar dataKey="memory" name="Memory" fill="#2fa879" radius={[3, 3, 0, 0]} maxBarSize={24} />
      </BarChart>
    </ResponsiveContainer>
  );
}
