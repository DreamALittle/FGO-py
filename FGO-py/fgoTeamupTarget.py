def read_teamup_target(section,key):
    return section.getint(key,fallback=0)

def master_skill2_target_key(target):
    return'\x67\x68\x69\x64\x65\x66'[target-1]if target in range(1,7)else None

def master_skill2_enemy_target_key(skill,target,enemyHp=None):
    if skill!=1:return None
    if enemyHp is None:return master_skill2_target_key(target)
    selected=select_attack_target(target,enemyHp)
    return master_skill2_target_key(selected+1)if selected is not None else None

def select_attack_target(preferred,enemyHp):
    target=preferred-1
    if target in range(3)and enemyHp[target]>0:return target
    living=[i for i,hp in enumerate(enemyHp)if hp>0]
    return max(living,key=enemyHp.__getitem__)if living else None
