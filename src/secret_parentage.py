import services
import sims4.commands
from sims.genealogy_tracker import FamilyRelationshipIndex

@sims4.commands.Command('secret.hello', command_type=sims4.commands.CommandType.Live)
def hello(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    output("Secret Parentage mod is working! (v3)")

@sims4.commands.Command('secret.parents', command_type=sims4.commands.CommandType.Live)
def parents(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        sim_info = services.active_sim_info()
        manager = services.sim_info_manager()
        for label, index in [("Mother", FamilyRelationshipIndex.MOTHER), ("Father", FamilyRelationshipIndex.FATHER)]:
            parent_id = sim_info.genealogy.get_parent_relation(index)
            parent = manager.get(parent_id) if parent_id else None
            if parent is not None:
                output("{}: {} {}".format(label, parent.first_name, parent.last_name))
            else:
                output("{}: none".format(label))
    except Exception as e:
        output("Error: {}".format(e))

@sims4.commands.Command('secret.list', command_type=sims4.commands.CommandType.Live)
def list_sims(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    for sim_info in services.active_household().sim_info_gen():
        output("{} {}: {}".format(sim_info.first_name, sim_info.last_name, sim_info.sim_id))

@sims4.commands.Command('secret.setfather', command_type=sims4.commands.CommandType.Live)
def set_father(child_id: int, father_id: int, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        manager = services.sim_info_manager()
        child = manager.get(child_id)
        father = manager.get(father_id)
        if child is None or father is None:
            output("Sim not found.")
            return
        child.genealogy.set_parent_relation(FamilyRelationshipIndex.FATHER, father)
        output("Father of {} set to {}.".format(child.first_name, father.first_name))
    except Exception as e:
        output("Error: {}".format(e))

@sims4.commands.Command('secret.listall', command_type=sims4.commands.CommandType.Live)
def list_all(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    for sim_info in services.sim_info_manager().get_all():
        if sim_info.is_young_adult_or_older:
            output("{} {} ({}): {}".format(sim_info.first_name, sim_info.last_name, sim_info.gender, sim_info.sim_id))

def swap_parent(child, old_parent, new_parent):
    genealogy = child.genealogy
    slot = genealogy.identify_parent_relation(old_parent)
    if slot is None:
        return False
    other_slot = FamilyRelationshipIndex.FATHER if slot == FamilyRelationshipIndex.MOTHER else FamilyRelationshipIndex.MOTHER
    other_id = genealogy.get_parent_relation(other_slot)
    other_parent = services.sim_info_manager().get(other_id) if other_id else None

    tree = services.family_tree_service()
    genealogy.clear_parent_relations()
    tree.clear_family_relations_between(child.sim_id, old_parent.sim_id)
    genealogy.set_parent_relation(slot, new_parent)
    if other_parent is not None:
        genealogy.set_parent_relation(other_slot, other_parent)
    tree.set_genealogy_bits([child, old_parent, new_parent], validate_current_bits=True)
    return True

@sims4.commands.Command('secret.swapparent', command_type=sims4.commands.CommandType.Live)
def swap_parent_command(child_id: int, old_id: int, new_id: int, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        manager = services.sim_info_manager()
        child = manager.get(child_id)
        old_parent = manager.get(old_id)
        new_parent = manager.get(new_id)
        if child is None or old_parent is None or new_parent is None:
            output("Sim not found.")
            return
        if swap_parent(child, old_parent, new_parent):
            output("Swapped {} for {} as {}'s parent.".format(old_parent.first_name, new_parent.first_name, child.first_name))
        else:
            output("{} is not a parent of {}.".format(old_parent.first_name, child.first_name))
    except Exception as e:
        output("Error: {}".format(e))

import json, os

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "SecretParentage_data.json")

def load_secrets():
    if not os.path.exists(DATA_PATH):
        return {}
    with open(DATA_PATH) as f:
        return json.load(f)

def save_secrets(secrets):
    with open(DATA_PATH, "w") as f:
        json.dump(secrets, f, indent=2)

def hide_parent(child, real_parent, fake_parent, knew=False):
    if not swap_parent(child, real_parent, fake_parent):
        return False
    secrets = load_secrets()
    secrets[str(child.sim_id)] = {"real": real_parent.sim_id, "fake": fake_parent.sim_id, "knew": bool(knew)}
    save_secrets(secrets)
    return True

def reveal_parent(child):
    secrets = load_secrets()
    entry = secrets.get(str(child.sim_id))
    if entry is None:
        return None
    manager = services.sim_info_manager()
    real_parent = manager.get(entry["real"])
    fake_parent = manager.get(entry["fake"])
    if real_parent is None or fake_parent is None:
        return None
    swap_parent(child, fake_parent, real_parent)
    del secrets[str(child.sim_id)]
    save_secrets(secrets)
    return real_parent

@sims4.commands.Command('secret.hide', command_type=sims4.commands.CommandType.Live)
def hide_command(child_id: int, real_id: int, fake_id: int, knew: int = 0, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        manager = services.sim_info_manager()
        child, real, fake = manager.get(child_id), manager.get(real_id), manager.get(fake_id)
        if child is None or real is None or fake is None:
            output("Sim not found.")
            return
        if hide_parent(child, real, fake, knew == 1):
            output("Secret kept: {} now believes {} is their parent.".format(child.first_name, fake.first_name))
        else:
            output("{} is not a parent of {}.".format(real.first_name, child.first_name))
    except Exception as e:
        output("Error: {}".format(e))

@sims4.commands.Command('secret.reveal', command_type=sims4.commands.CommandType.Live)
def reveal_command(child_id: int, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        child = services.sim_info_manager().get(child_id)
        if child is None:
            output("Sim not found.")
            return
        real = reveal_parent(child)
        if real is None:
            output("No secret stored for {}.".format(child.first_name))
        else:
            output("Revealed: {}'s real parent is {}.".format(child.first_name, real.first_name))
    except Exception as e:
        output("Error: {}".format(e))

@sims4.commands.Command('secret.secrets', command_type=sims4.commands.CommandType.Live)
def secrets_command(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    secrets = load_secrets()
    if not secrets:
        output("No secrets stored.")
    for child_id, entry in secrets.items():
        output("Child {}: real {}, fake {}".format(child_id, entry["real"], entry["fake"]))

from sims.aging.aging_mixin import AgingMixin
from sims.sim_info_types import Age

def show_notification(sim_info, title, message):
    try:
        from sims4.localization import LocalizationHelperTuning
        from ui.ui_dialog_notification import UiDialogNotification
        dialog = UiDialogNotification.TunableFactory().default(
            sim_info,
            title=lambda **_: LocalizationHelperTuning.get_raw_text(title),
            text=lambda **_: LocalizationHelperTuning.get_raw_text(message),
        )
        dialog.show_dialog()
    except Exception:
        pass

_original_change_age = AgingMixin.change_age

def _patched_change_age(self, *args, **kwargs):
    result = _original_change_age(self, *args, **kwargs)
    try:
        if self.age == Age.TEEN and str(self.sim_id) in load_secrets():
            entry = load_secrets()[str(self.sim_id)]
            fake = services.sim_info_manager().get(entry["fake"])
            real = reveal_parent(self)
            if real is not None:
                fake_name = fake.first_name if fake is not None else "your parent"
                show_notification(
                    self,
                    "A Family Secret",
                    "{} found an old letter... {} isn't their biological parent. Their real parent is {}.".format(self.first_name, fake_name, real.first_name),
                )
                start_anger(self)
                apply_reactions(self, real, fake, entry.get("knew", False))
    except Exception:
        pass
    return result

AgingMixin.change_age = _patched_change_age

@sims4.commands.Command('secret.findbuff', command_type=sims4.commands.CommandType.Live)
def find_buff(keyword=None, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    output("Searching for: {}".format(keyword))
    try:
        from sims4.resources import Types
        manager = services.get_instance_manager(Types.BUFF)
        matches = []
        for buff in manager.types.values():
            name = buff.__name__
            if keyword.lower() in name.lower():
                matches.append("{}: {}".format(name, buff.guid64))
        matches.sort()
        out_path = os.path.join(os.path.dirname(DATA_PATH), "SecretParentage_search.txt")
        with open(out_path, "w") as f:
            f.write("\n".join(matches))
        output("{} matches saved to SecretParentage_search.txt".format(len(matches)))
    except Exception as e:
        output("Error: {}".format(e))

@sims4.commands.Command('secret.buff', command_type=sims4.commands.CommandType.Live)
def give_buff(sim_id: int, buff_id: int, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        from sims4.resources import Types
        sim_info = services.sim_info_manager().get(sim_id)
        buff_type = services.get_instance_manager(Types.BUFF).get(buff_id)
        if sim_info is None or buff_type is None:
            output("Sim or moodlet not found.")
            return
        sim_info.add_buff_from_op(buff_type)
        output("Gave {} the moodlet {}.".format(sim_info.first_name, buff_type.__name__))
    except Exception as e:
        output("Error: {}".format(e))

ANGER_BUFF_ID = 306140
ANGER_REFRESHES = 5
_anger_alarms = {}

def give_buff_by_id(sim_info, buff_id):
    from sims4.resources import Types
    buff_type = services.get_instance_manager(Types.BUFF).get(buff_id)
    if buff_type is not None:
        sim_info.add_buff_from_op(buff_type)

def start_anger(sim_info):
    import alarms
    from date_and_time import create_time_span
    give_buff_by_id(sim_info, ANGER_BUFF_ID)
    state = {"left": ANGER_REFRESHES}

    def _tick(handle):
        give_buff_by_id(sim_info, ANGER_BUFF_ID)
        state["left"] -= 1
        if state["left"] <= 0:
            alarms.cancel_alarm(handle)
            _anger_alarms.pop(sim_info.sim_id, None)

    handle = alarms.add_alarm(sim_info, create_time_span(hours=12), _tick, repeating=True)
    _anger_alarms[sim_info.sim_id] = handle

@sims4.commands.Command('secret.anger', command_type=sims4.commands.CommandType.Live)
def anger_command(sim_id: int, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is None:
            output("Sim not found.")
            return
        start_anger(sim_info)
        output("{} is angry for the next 3 days.".format(sim_info.first_name))
    except Exception as e:
        output("Error: {}".format(e))


def change_friendship(sim_info, target, amount):
    from relationships.relationship_track import RelationshipTrack
    sim_info.relationship_tracker.add_relationship_score(target.sim_id, amount, RelationshipTrack.FRIENDSHIP_TRACK)

def find_affair_parent(child, real, fake=None):
    manager = services.sim_info_manager()
    skip = {real.sim_id}
    if fake is not None:
        skip.add(fake.sim_id)
    for parent_id in child.genealogy.get_parent_sim_ids():
        if parent_id not in skip:
            return manager.get(parent_id)
    return None

def apply_reactions(child, real, fake, knew):
    affair = find_affair_parent(child, real, fake)
    if affair is not None:
        change_friendship(child, affair, -40)
    if fake is not None:
        change_friendship(child, fake, -20 if knew else 10)
    change_friendship(child, real, -10)

@sims4.commands.Command('secret.react', command_type=sims4.commands.CommandType.Live)
def react_command(child_id: int, real_id: int, fake_id: int, knew: int = 0, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        manager = services.sim_info_manager()
        child, real, fake = manager.get(child_id), manager.get(real_id), manager.get(fake_id)
        if child is None or real is None or fake is None:
            output("Sim not found.")
            return
        apply_reactions(child, real, fake, knew == 1)
        output("Reactions applied to {}.".format(child.first_name))
    except Exception as e:
        output("Error: {}".format(e))

from sims.pregnancy.pregnancy_tracker import PregnancyTracker

def detect_affair(parent_a, parent_b):
    if parent_b is None:
        return None
    tree = services.family_tree_service()
    manager = services.sim_info_manager()
    for parent, other in ((parent_a, parent_b), (parent_b, parent_a)):
        for spouse_id in tree.get_spouses_of_sim(parent.sim_id):
            if spouse_id != other.sim_id:
                spouse = manager.get(spouse_id)
                if spouse is not None:
                    return other, spouse
    return None

_original_initialize_sim_info = PregnancyTracker.initialize_sim_info

def _patched_initialize_sim_info(sim_info, parent_a, parent_b, *args, **kwargs):
    _original_initialize_sim_info(sim_info, parent_a, parent_b, *args, **kwargs)
    try:
        if sim_info.household is not services.active_household():
            return
        found = detect_affair(parent_a, parent_b)
        if found is None:
            return
        real, fake = found
        ask_birth_choice(sim_info, real, fake)
    except Exception:
        pass

PregnancyTracker.initialize_sim_info = staticmethod(_patched_initialize_sim_info)


CHOICE_SECRET = 101
CHOICE_SECRET_KNEW = 102
CHOICE_TRUTH = 103
_pending_births = {}

def ask_birth_choice(baby, real, fake):
    key = (real.sim_id, fake.sim_id)
    group = _pending_births.get(key)
    if group is not None:
        group["babies"].append(baby)
        return
    group = {"babies": [baby]}
    _pending_births[key] = group

    from sims4.localization import LocalizationHelperTuning
    from ui.ui_dialog import UiDialog, UiDialogResponse

    def raw(text):
        return lambda **_: LocalizationHelperTuning.get_raw_text(text)

    dialog = UiDialog.TunableFactory().default(
        baby,
        title=raw("A Secret Is Born"),
        text=raw("{} was just born. {} is the real parent, but {} is married into the family. What happens now?".format(baby.first_name, real.first_name, fake.first_name)),
    )
    dialog.set_responses((
        UiDialogResponse(dialog_response_id=CHOICE_SECRET, text=raw("Keep it secret"), sort_order=0),
        UiDialogResponse(dialog_response_id=CHOICE_SECRET_KNEW, text=raw("Keep it secret, {} knows".format(fake.first_name)), sort_order=1),
        UiDialogResponse(dialog_response_id=CHOICE_TRUTH, text=raw("Tell the truth"), sort_order=2),
    ))

    def on_response(d):
        _pending_births.pop(key, None)
        try:
            choice = d.response
            if choice == CHOICE_SECRET or choice == CHOICE_SECRET_KNEW:
                for b in group["babies"]:
                    hide_parent(b, real, fake, choice == CHOICE_SECRET_KNEW)
        except Exception:
            pass

    dialog.add_listener(on_response)
    dialog.show_dialog()
