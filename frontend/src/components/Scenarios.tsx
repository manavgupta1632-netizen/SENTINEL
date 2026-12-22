import { Waypoints, MoveHorizontal, Timer, Fence } from "lucide-react";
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
];
export default function Scenarios({
  load,
  disabled,

  movement,
}: {
  load: (id: string) => void;
  disabled: boolean;

  movement: boolean;
}) {
  return (
    <section className="scenarios">
      <div className="toolbar">
        <h2>Scenario demos</h2>
        <small>
          Choose a scene, then press Start. All four use simulated tracks.
        </small>
      </div>
      <div className="presets">
        {examples.map(({ id, title, hint, icon: Icon }) => {
          return (
            <button key={id} disabled={disabled} onClick={() => load(id)}>
              <Icon />
              <span>
                {title}
                <small>{hint}</small>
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
