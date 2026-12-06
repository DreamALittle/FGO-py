def read_teamup_target(section,key):
    return section.getint(key,fallback=0)

def master_skill2_target_key(target):
    return'\x67\x68\x69'[target-1]if target in(1,2,3)else None

def master_skill2_enemy_target_key(skill,target):
    return master_skill2_target_key(target)if skill==1 else None

def select_attack_target(preferred,enemyHp):
    target=preferred-1
    if target in range(3)and enemyHp[target]>0:return target
    living=[i for i,hp in enumerate(enemyHp)if hp>0]
    return max(living,key=enemyHp.__getitem__)if living else None
