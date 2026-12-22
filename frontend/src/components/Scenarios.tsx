import {
  Waypoints,
  MoveHorizontal,
  Timer,
  Fence,
  ScanSearch,
} from "lucide-react";
const examples = [
  {
    id: "movement",
    title: "Restricted movement",
    hint: "Repeated turns and visits",
    icon: Waypoints,
  },
  {
    id: "border",
    title: "Border crossing",
    hint: "Cross a virtual line",
    icon: MoveHorizontal,
  },
  {
    id: "dwell",
    title: "Loitering",
    hint: "Stay in a no-entry zone",
    icon: Timer,
  },
  {
    id: "fence",
    title: "Fence region",
    hint: "Enter and exit a strip",
    icon: Fence,
  },
  {
    id: "knife",
    title: "Knife candidate",
    hint: "Licensed still · Real model",
    icon: ScanSearch,
  },
];
export default function Scenarios({
  load,
  disabled,
  kitchen,
  movement,
}: {
  load: (id: string) => void;
  disabled: boolean;
  kitchen: boolean;
  movement: boolean;
}) {
  return (
    <section className="scenarios">
      <div className="toolbar">
        <h2>Scenario demos</h2>
        <small>
          Choose a scene, then press Start. The first four use simulated tracks.
        </small>
      </div>
      <div className="presets">
        {examples.map(({ id, title, hint, icon: Icon }) => {
          const unavailable = id === "knife" && !kitchen;
          return (
            <button
              key={id}
              disabled={disabled || unavailable}
              onClick={() => load(id)}
            >
              <Icon />
              <span>
                {title}
                <small>{unavailable ? "Sample or model missing" : hint}</small>
              </span>
            </button>
          );
        })}
      </div>
      {!movement && (
        <p>
          Enable movement observations in Settings to see repeated turns, repeat
          visits and stationary events.
        </p>
      )}
    </section>
  );
}
