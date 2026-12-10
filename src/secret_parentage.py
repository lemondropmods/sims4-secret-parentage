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
