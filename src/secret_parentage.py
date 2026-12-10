import services
import sims4.commands
from sims.genealogy_tracker import FamilyRelationshipIndex

@sims4.commands.Command('secret.hello', command_type=sims4.commands.CommandType.Live)
def hello(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    output("Secret Parentage mod is working!")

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
