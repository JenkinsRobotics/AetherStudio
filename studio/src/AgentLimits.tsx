import { Checkbox } from "@aether/ui";
import { commandFamilies, isDisabled, setAllowed, type AgentLimits } from "./agent-limits";

type Props = {
  limits: AgentLimits;
  /** Empty for organization-wide limits. */
  user?: string;
  busy: boolean;
  run: (path: string, data: object, message: string) => Promise<boolean>;
};
/** Checked = agents may use the command. Each change saves at once, like Application access. */
export function AgentLimitsEditor({ limits, user = "", busy, run }: Props) {
  const own = user ? limits.users[user] ?? [] : limits.organization;
  const inherited = user ? limits.organization : [];
  const save = (ids: string[], allowed: boolean) =>
    run("/api/admin/agent-limits", { user, disabled: setAllowed(own, limits.commands, ids, allowed) }, "AI agent limits updated.");
  return (
    <div className="policy-list">
      {commandFamilies(limits.commands).map(([family, list]) => {
        const open = list.filter(c => !isDisabled(inherited, c.id));
        return (
          <fieldset key={family} disabled={busy || !open.length}>
            <legend>{family}</legend>
            <Checkbox
              label={`All ${family} commands`}
              checked={open.length > 0 && open.every(c => !isDisabled(own, c.id))}
              onChange={e => void save(open.map(c => c.id), e.target.checked)}
            />
            {list.map(c => (
              <Checkbox
                key={c.id}
                label={c.title}
                description={`${c.id}${c.writes ? " · changes data" : ""}${isDisabled(inherited, c.id) ? " · off for everyone" : ""}`}
                checked={!isDisabled(own, c.id) && !isDisabled(inherited, c.id)}
                disabled={isDisabled(inherited, c.id)}
                onChange={e => void save([c.id], e.target.checked)}
              />
            ))}
          </fieldset>
        );
      })}
    </div>
  );
}
