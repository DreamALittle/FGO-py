import platform
from PySide6.QtWidgets import QDialog
import fgoKernel
from fgoTeamupParser import IniParser
from fgoTeamupTarget import read_teamup_target
from fgoTeamupDialog import Ui_Teamup
logger=fgoKernel.getLogger('Teamup')

class Teamup(QDialog, Ui_Teamup):
    def __init__(self,parent=None,team='DEFAULT'):
        super().__init__(parent)
        self.setupUi(self)
        if platform.system()=='Darwin':self.setStyleSheet("QWidget{font-family:\"PingFang SC\";font-size:15px}")
        self.teamup=IniParser('fgoTeamup.ini')
        self.CBB_MASTER_SKILL2_TARGET.addItem('自动（兼容旧配置）',0)
        self.CBB_MASTER_SKILL2_TARGET.addItems(['1 - g（左）','2 - h（中）','3 - i（右）'])
        for index in range(1,4):self.CBB_MASTER_SKILL2_TARGET.setItemData(index,index)
        self.CBB_ATTACK_TARGET.addItem('自动（最高HP）',0)
        self.CBB_ATTACK_TARGET.addItems(['1 - g（左）','2 - h（中）','3 - i（右）'])
        for index in range(1,4):self.CBB_ATTACK_TARGET.setItemData(index,index)
        self.CBB_TEAM.addItem('DEFAULT')
        self.CBB_TEAM.addItems(self.teamup.sections())
        if team!='DEFAULT' and not self.teamup.has_section(team):team='DEFAULT'
        self.CBB_TEAM.setCurrentText(team)
    def load(self,team):
        (lambda skillInfo:[getattr(self,f'TXT_SKILL_{i}_{j}_{k}').setValue(skillInfo[i][j][k])for i in range(6)for j in range(3)for k in range(4)])(eval(self.teamup[team]['skillInfo']))
        (lambda houguInfo:[getattr(self,f'TXT_HOUGU_{i}_{j}').setValue(houguInfo[i][j])for i in range(6)for j in range(2)])(eval(self.teamup[team]['houguInfo']))
        (lambda masterSkill:[getattr(self,f'TXT_MASTER_{i}_{j}').setValue(masterSkill[i][j])for i in range(3)for j in range(4+(i==2))])(eval(self.teamup[team]['masterSkill']))
        for combo,key in ((self.CBB_MASTER_SKILL2_TARGET,'masterSkill2EnemyTarget'),(self.CBB_ATTACK_TARGET,'attackTarget')):
            combo.setCurrentIndex(max(0,combo.findData(read_teamup_target(self.teamup[team],key))))
    def save(self):
        if not self.CBB_TEAM.currentText():return
        self.teamup[self.CBB_TEAM.currentText()]={
            'skillInfo':str([[[getattr(self,f'TXT_SKILL_{i}_{j}_{k}').value()for k in range(4)]for j in range(3)]for i in range(6)]).replace(' ',''),
            'houguInfo':str([[getattr(self,f'TXT_HOUGU_{i}_{j}').value()for j in range(2)]for i in range(6)]).replace(' ',''),
            'masterSkill':str([[getattr(self,f'TXT_MASTER_{i}_{j}').value()for j in range(4+(i==2))]for i in range(3)]).replace(' ',''),
            'masterSkill2EnemyTarget':str(self.CBB_MASTER_SKILL2_TARGET.currentData()),
            'attackTarget':str(self.CBB_ATTACK_TARGET.currentData())}
        with open('fgoTeamup.ini','w')as f:self.teamup.write(f)
    def reset(self):
        self.CBB_TEAM.setCurrentText('DEFAULT')
        self.load('DEFAULT')
    def accept(self):
        fgoKernel.ClassicTurn.skillInfo=[[[getattr(self,f'TXT_SKILL_{i}_{j}_{k}').value()for k in range(4)]for j in range(3)]for i in range(6)]
        fgoKernel.ClassicTurn.houguInfo=[[getattr(self,f'TXT_HOUGU_{i}_{j}').value()for j in range(2)]for i in range(6)]
        fgoKernel.ClassicTurn.masterSkill=[[getattr(self,f'TXT_MASTER_{i}_{j}').value()for j in range(4+(i==2))]for i in range(3)]
        fgoKernel.ClassicTurn.masterSkill2EnemyTarget=self.CBB_MASTER_SKILL2_TARGET.currentData()
        fgoKernel.ClassicTurn.attackTarget=self.CBB_ATTACK_TARGET.currentData()
        logger.info('Using team profile %s with master skills %s',self.CBB_TEAM.currentText(),fgoKernel.ClassicTurn.masterSkill)
        return super().accept()
