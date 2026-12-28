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
        <CartesianGrid stroke="#edf0f3" vertical={false} />
        <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: "#77818b", fontSize: 11 }} />
        <YAxis domain={[0, 100]} axisLine={false} tickLine={false} tick={{ fill: "#9aa2aa", fontSize: 10 }} />
        <Tooltip cursor={{ fill: "#f6f8fa" }} contentStyle={{ border: "1px solid #e4e8ec", borderRadius: 6, fontSize: 12 }} />
        <Bar dataKey="cpu" name="CPU" fill="#5578d1" radius={[3, 3, 0, 0]} maxBarSize={24} />
        <Bar dataKey="memory" name="Memory" fill="#49a995" radius={[3, 3, 0, 0]} maxBarSize={24} />
      </BarChart>
    </ResponsiveContainer>
  );
}
