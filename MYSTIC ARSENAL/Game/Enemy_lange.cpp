#include "stdafx.h"
#include "Enemy_lange.h"



void Enemy_lange::InitModel()
{
	m_animationClips[enAnimClip_Idle].Load("Assets/animData/enemy1_idle.tka");
	m_animationClips[enAnimClip_Idle].SetLoopFlag(true);
	m_animationClips[enAnimClip_Death].Load("Assets/animData/enemy1_death.tka");
	m_animationClips[enAnimClip_Death].SetLoopFlag(false);

	m_modelRender.Init("Assets/modelData/enemy1.tkm", m_animationClips, enAnimClip_Num);
	m_modelRender.SetScale(1.5f, 1.5f, 1.5f);
	m_characterController.Init(25.0f, 125.0f, m_position);
	m_bodyCenterHeight = 80.0f;
	m_bodyRadius = 70.0f;

}





