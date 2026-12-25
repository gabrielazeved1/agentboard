import time
from dataclasses import dataclass
from enum import Enum


class SessionState(Enum):
    WORKING = "working"
    WAITING = "waiting"
    STOPPED = "stopped"


class ProjectState(Enum):
    WORKING = "working"
    WAITING = "waiting"
    STOPPED = "stopped"
    NO_SIGNAL = "no_signal"


@dataclass
class Session:
    session_id: str
    project: str
    state: SessionState
    last_event_at: float


WORKING_EVENTS = {"UserPromptSubmit", "PreToolUse", "PostToolUse"}
WAITING_NOTIFICATION_TYPES = {"permission_prompt", "elicitation_dialog"}

# do mais para o menos importante para quem olha a tela
PROJECT_PRIORITY = (
    ProjectState.WAITING,
    ProjectState.WORKING,
    ProjectState.NO_SIGNAL,
    ProjectState.STOPPED,
)


def state_for_event(hook_event_name, notification_type):
    if hook_event_name in WORKING_EVENTS:
        return SessionState.WORKING
    if hook_event_name == "PermissionRequest":
        return SessionState.WAITING
    if hook_event_name == "Notification" and notification_type in WAITING_NOTIFICATION_TYPES:
        return SessionState.WAITING
    if hook_event_name in ("Stop", "SessionStart"):
        return SessionState.STOPPED
    return None


class Tracker:
    def __init__(self, project_names, silence_seconds, clock=time.monotonic):
        self._project_names = tuple(project_names)
        self._silence_seconds = silence_seconds
        self._clock = clock
        self.sessions = {}

    def apply(self, project, session_id, hook_event_name, notification_type=None):
        if hook_event_name == "SessionEnd":
            self.sessions.pop(session_id, None)
            return
        new_state = state_for_event(hook_event_name, notification_type)
        if new_state is None:
            return
        session = self.sessions.get(session_id)
        if session is None:
            if project not in self._project_names:
                return
            self.sessions[session_id] = Session(session_id, project, new_state, self._clock())
            return
        if hook_event_name != "SessionStart":
            session.state = new_state
        session.last_event_at = self._clock()

    def project_states(self):
        states = {name: ProjectState.STOPPED for name in self._project_names}
        for session in self.sessions.values():
            shown = self._shown_state(session)
            states[session.project] = min(
                states[session.project], shown, key=PROJECT_PRIORITY.index
            )
        return states

    # sem sinal não é guardado: é calculado aqui, pelo horário do último evento
    def _shown_state(self, session):
        silent_for = self._clock() - session.last_event_at
        if session.state != SessionState.STOPPED and silent_for > self._silence_seconds:
            return ProjectState.NO_SIGNAL
        return ProjectState[session.state.name]
