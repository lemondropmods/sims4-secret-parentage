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
    fix_step_label(old_parent, child)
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

MODS_DIR = os.path.dirname(DATA_PATH)

def get_data_path():
    try:
        guid = services.get_persistence_service().get_save_slot_proto_guid()
    except Exception:
        guid = 0
    return os.path.join(MODS_DIR, "SecretParentage_{}.json".format(guid))

def _read_json(path):
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)

def _write_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def load_secrets():
    return _read_json(get_data_path())

def save_secrets(secrets):
    _write_json(get_data_path(), secrets)

def cleanup_secrets():
    manager = services.sim_info_manager()
    secrets = load_secrets()
    moved = 0
    removed = 0
    legacy = _read_json(DATA_PATH)
    if legacy:
        for child_id in list(legacy):
            if manager.get(int(child_id)) is not None:
                secrets[child_id] = legacy.pop(child_id)
                moved += 1
        if legacy:
            _write_json(DATA_PATH, legacy)
        else:
            os.remove(DATA_PATH)
    for child_id in list(secrets):
        if manager.get(int(child_id)) is None:
            del secrets[child_id]
            removed += 1
    for child_id, entry in list(secrets.items()):
        if entry.get("revealed"):
            child = manager.get(int(child_id))
            if child is not None and entry["fake"] in list(child.genealogy.get_parent_sim_ids()):
                entry["revealed"] = False
            else:
                del secrets[child_id]
    save_secrets(secrets)
    return moved, removed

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
    if entry is None or entry.get("revealed"):
        return None
    manager = services.sim_info_manager()
    real_parent = manager.get(entry["real"])
    fake_parent = manager.get(entry["fake"])
    if real_parent is None or fake_parent is None:
        return None
    swap_parent(child, fake_parent, real_parent)
    entry["revealed"] = True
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
        output("Child {}: real {}, fake {}, knew {}, revealed {}".format(child_id, entry["real"], entry["fake"], entry.get("knew", False), entry.get("revealed", False)))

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
        entry = load_secrets().get(str(self.sim_id))
        if self.age == Age.TEEN and entry is not None and not entry.get("revealed"):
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

def get_anger_path():
    return get_data_path().replace(".json", "_anger.json")

def _now_ticks():
    return services.time_service().sim_now.absolute_ticks()

def _run_anger_alarm(sim_info, end_ticks, first_delay_ticks=None):
    import alarms
    from date_and_time import create_time_span, TimeSpan
    old = _anger_alarms.pop(sim_info.sim_id, None)
    if old is not None:
        alarms.cancel_alarm(old)
    if first_delay_ticks is None:
        give_buff_by_id(sim_info, ANGER_BUFF_ID)
        first_delay = create_time_span(hours=12)
    else:
        first_delay = TimeSpan(max(1, first_delay_ticks))

    def _tick(handle):
        if _now_ticks() >= end_ticks:
            alarms.cancel_alarm(handle)
            _anger_alarms.pop(sim_info.sim_id, None)
            anger = _read_json(get_anger_path())
            anger.pop(str(sim_info.sim_id), None)
            _write_json(get_anger_path(), anger)
            return
        give_buff_by_id(sim_info, ANGER_BUFF_ID)

    handle = alarms.add_alarm(sim_info, first_delay, _tick, repeating=True, repeating_time_span=create_time_span(hours=12))
    _anger_alarms[sim_info.sim_id] = handle

def start_anger(sim_info):
    from date_and_time import create_time_span
    now = _now_ticks()
    end = now + create_time_span(days=3).in_ticks()
    anger = _read_json(get_anger_path())
    anger[str(sim_info.sim_id)] = {"start": now, "end": end}
    _write_json(get_anger_path(), anger)
    _run_anger_alarm(sim_info, end)

def resume_anger():
    manager = services.sim_info_manager()
    anger = _read_json(get_anger_path())
    now = _now_ticks()
    for sim_id, entry in list(anger.items()):
        sim_info = manager.get(int(sim_id))
        if sim_info is None or now < entry["start"] or now >= entry["end"]:
            del anger[sim_id]
            continue
        from date_and_time import create_time_span
        period = create_time_span(hours=12).in_ticks()
        elapsed = now - entry["start"]
        next_refresh = entry["start"] + ((elapsed // period) + 1) * period
        from sims4.resources import Types
        buff_type = services.get_instance_manager(Types.BUFF).get(ANGER_BUFF_ID)
        if buff_type is not None and not sim_info.has_buff(buff_type):
            sim_info.add_buff_from_op(buff_type)
        _run_anger_alarm(sim_info, entry["end"], next_refresh - now)
    _write_json(get_anger_path(), anger)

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
        if knew:
            change_friendship(child, fake, -20)
        else:
            import random
            if random.random() < BOND_CHANCE:
                change_friendship(child, fake, 25)
                change_friendship(fake, child, 25)
                show_notification(
                    child,
                    "Lied To Together",
                    "{} and {} were both kept in the dark. Somehow, it brought them closer.".format(child.first_name, fake.first_name),
                )
            else:
                change_friendship(child, fake, -25)
                change_friendship(fake, child, -25)
                show_notification(
                    child,
                    "Drifting Apart",
                    "{} can't look at {} the same way anymore, and {} feels it too.".format(fake.first_name, child.first_name, child.first_name),
                )
    change_friendship(child, real, -10)
    if fake is not None and affair is not None:
        if knew:
            give_buff_by_id(fake, SPOUSE_SAD_BUFF_ID)
        else:
            give_buff_by_id(fake, ANGER_BUFF_ID)
            change_romance(fake, affair, -40)
            change_friendship(fake, affair, -30)
            change_friendship(fake, real, -30)
            show_notification(
                fake,
                "Another Heart Breaks",
                "{} just learned the truth too. {} isn't theirs, and {} kept it from them all these years.".format(fake.first_name, child.first_name, affair.first_name),
            )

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
                if choice == CHOICE_SECRET_KNEW:
                    birth_knew_drama(group["babies"][0], real, fake)
        except Exception:
            pass

    dialog.add_listener(on_response)
    dialog.show_dialog()


@sims4.commands.Command('secret.cleanup', command_type=sims4.commands.CommandType.Live)
def cleanup_command(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        moved, removed = cleanup_secrets()
        output("Moved {} secrets into this save, removed {} orphans.".format(moved, removed))
        output("File: {}".format(os.path.basename(get_data_path())))
    except Exception as e:
        output("Error: {}".format(e))

from zone import Zone

_original_loading_finished = Zone.on_loading_screen_animation_finished

def _patched_loading_finished(self, *args, **kwargs):
    result = _original_loading_finished(self, *args, **kwargs)
    try:
        cleanup_secrets()
        resume_anger()
    except Exception:
        pass
    return result

Zone.on_loading_screen_animation_finished = _patched_loading_finished

@sims4.commands.Command('secret.calm', command_type=sims4.commands.CommandType.Live)
def calm_command(sim_id: int, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        import alarms
        from sims4.resources import Types
        sim_info = services.sim_info_manager().get(sim_id)
        if sim_info is None:
            output("Sim not found.")
            return
        handle = _anger_alarms.pop(sim_info.sim_id, None)
        if handle is not None:
            alarms.cancel_alarm(handle)
        anger = _read_json(get_anger_path())
        anger.pop(str(sim_info.sim_id), None)
        _write_json(get_anger_path(), anger)
        buff_type = services.get_instance_manager(Types.BUFF).get(ANGER_BUFF_ID)
        if buff_type is not None:
            sim_info.remove_buff_by_type(buff_type)
        output("{} has calmed down.".format(sim_info.first_name))
    except Exception as e:
        output("Error: {}".format(e))


SPOUSE_SAD_BUFF_ID = 306139

def change_romance(sim_info, target, amount):
    from relationships.relationship_track import RelationshipTrack
    sim_info.relationship_tracker.add_relationship_score(target.sim_id, amount, RelationshipTrack.ROMANCE_TRACK)

def birth_knew_drama(baby, real, fake):
    affair = find_affair_parent(baby, real, fake)
    give_buff_by_id(fake, SPOUSE_SAD_BUFF_ID)
    if affair is not None:
        change_romance(fake, affair, -30)
        change_friendship(fake, affair, -20)
    change_friendship(fake, real, -30)

BOND_CHANCE = 0.6

@sims4.commands.Command('secret.relbits', command_type=sims4.commands.CommandType.Live)
def relbits_command(sim_a: int, sim_b: int, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        tree = services.family_tree_service()
        output("Family bit A->B: {}".format(tree.get_family_relationship_bit(sim_a, sim_b)))
        output("Family bit B->A: {}".format(tree.get_family_relationship_bit(sim_b, sim_a)))
        sim_info = services.sim_info_manager().get(sim_a)
        bits = sim_info.relationship_tracker.get_all_bits(sim_b)
        output("All bits A->B: {}".format(", ".join(b.__name__ for b in bits)))
    except Exception as e:
        output("Error: {}".format(e))

@sims4.commands.Command('secret.findbit', command_type=sims4.commands.CommandType.Live)
def find_bit(keyword=None, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        from sims4.resources import Types
        manager = services.get_instance_manager(Types.RELATIONSHIP_BIT)
        matches = sorted("{}: {}".format(b.__name__, b.guid64) for b in manager.types.values() if keyword.lower() in b.__name__.lower())
        out_path = os.path.join(MODS_DIR, "SecretParentage_search.txt")
        with open(out_path, "w") as f:
            f.write("\n".join(matches))
        output("{} matches saved to SecretParentage_search.txt".format(len(matches)))
    except Exception as e:
        output("Error: {}".format(e))


STEPCHILD_BIT_ID = 468544

def fix_step_label(old_parent, child):
    try:
        from sims4.resources import Types
        tree = services.family_tree_service()
        spouses = tree.get_spouses_of_sim(old_parent.sim_id)
        parents = set(child.genealogy.get_parent_sim_ids())
        if not (spouses & parents):
            return False
        tracker = old_parent.relationship_tracker
        for bit in list(tracker.get_all_bits(child.sim_id)):
            if "ChildInLaw" in bit.__name__:
                tracker.remove_relationship_bit(child.sim_id, bit)
        step_bit = services.get_instance_manager(Types.RELATIONSHIP_BIT).get(STEPCHILD_BIT_ID)
        if step_bit is not None:
            tracker.add_relationship_bit(child.sim_id, step_bit)
        return True
    except Exception:
        return False

@sims4.commands.Command('secret.fixlabel', command_type=sims4.commands.CommandType.Live)
def fixlabel_command(old_parent_id: int, child_id: int, _connection=None):
    output = sims4.commands.CheatOutput(_connection)
    manager = services.sim_info_manager()
    old_parent, child = manager.get(old_parent_id), manager.get(child_id)
    if old_parent is None or child is None:
        output("Sim not found.")
        return
    output("Fixed." if fix_step_label(old_parent, child) else "Nothing to fix.")

from family_tree.family_tree_service import FamilyTreeService

_original_get_family_bit = FamilyTreeService.get_family_relationship_bit

def _patched_get_family_bit(self, source_sim_id, target_sim_id, *args, **kwargs):
    result = _original_get_family_bit(self, source_sim_id, target_sim_id, *args, **kwargs)
    try:
        if result is None or "ChildInLaw" not in result.__name__:
            return result
        manager = services.sim_info_manager()
        source = manager.get(source_sim_id)
        target = manager.get(target_sim_id)
        if source is None or target is None:
            return result
        source_children = set(source.genealogy.get_children_sim_ids_gen())
        target_spouses = self.get_spouses_of_sim(target_sim_id)
        if source_children & target_spouses:
            return result
        source_spouses = self.get_spouses_of_sim(source_sim_id)
        target_parents = set(target.genealogy.get_parent_sim_ids())
        if source_spouses & target_parents:
            from sims4.resources import Types
            step_bit = services.get_instance_manager(Types.RELATIONSHIP_BIT).get(STEPCHILD_BIT_ID)
            if step_bit is not None:
                return step_bit
    except Exception:
        pass
    return result

FamilyTreeService.get_family_relationship_bit = _patched_get_family_bit
