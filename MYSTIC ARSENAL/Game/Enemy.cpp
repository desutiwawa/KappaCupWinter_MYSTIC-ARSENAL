#include "stdafx.h"
#include "Enemy.h"
#include "Player.h"
#include "EnemyMagic.h"
#include "ScoreManager.h"
#include "Game.h"
#include "DamageText.h"


bool Enemy::Start()
{
	
	InitModel();
	m_modelRender.SetPosition(m_position);
	m_player = FindGO<Player>("player");
	return true;
}

void Enemy::Update()
{
	Game* game = FindGO<Game>("game");
	if (game != nullptr && game->IsTimeStopped()) return;
	if (m_player == nullptr) return;

	if (m_isDying)
	{
		m_modelRender.Update();
		if (!m_modelRender.IsPlayingAnimation())
		{
			m_deadTimer += g_gameTime->GetFrameDeltaTime();
			if (m_deadTimer >= 0.3f)
			{
				DeleteGO(this);
			}
		}
		return;
	}

	m_moveSpeed.x = 0.0f;
	m_moveSpeed.z = 0.0f;

	Chase();
	Turn();

	Gravity();
	CheckHit();

	m_position = m_characterController.Execute(m_moveSpeed, 1.0f / 60.0f);

	m_modelRender.SetPosition(m_position);
	m_modelRender.SetRotation(m_rotation);
	m_modelRender.Update();
	


}


void Enemy::InitModel()
{
	m_animationClips[enAnimClip_Idle].Load("Assets/animData/enemy2_idle.tka");
	m_animationClips[enAnimClip_Idle].SetLoopFlag(true);
	m_animationClips[enAnimClip_Death].Load("Assets/animData/enemy2_death.tka");
	m_animationClips[enAnimClip_Death].SetLoopFlag(false);

	m_modelRender.Init("Assets/modelData/Enemy2/WraithKnight.tkm", m_animationClips, enAnimClip_Num);
	m_characterController.Init(45.0f, 130.0f, m_position);
	m_modelRender.SetScale(1.3f, 1.3f, 1.3f);
	m_bodyCenterHeight = 50.0f;
	m_bodyRadius = 150.0f;

}



Vector3 Enemy::GetToPlayerXZ()const
{
	Vector3 toPlayer = m_player->position - m_position;
	toPlayer.y = 0.0f;
	return toPlayer;
}

void Enemy::Chase()
{
	Vector3 toPlayer = GetToPlayerXZ();
	
	//触れるくらい近ければ止まる
	if (toPlayer.Length() <= m_attackRange)
	{
		return;
	}

	toPlayer.Normalize();
	m_moveSpeed += toPlayer * m_walkSpeed;

}

void Enemy::CheckHit()
{
	//高さが離れすぎると当てないようにする
	float heightDiff = fabsf(m_player->position.y - m_position.y);
	if (heightDiff > 100.0f)
	{
		return;
	}
	if (GetToPlayerXZ().Length() <= m_attackRange)
	{
		m_player->Damage(m_attackDamage);
		
	}
}

void Enemy::Gravity()
{
	if (m_characterController.IsOnGround() == false)
	{
		m_moveSpeed.y -= 50.0f;
	}
	else {}
}

void Enemy::Turn()
{
	Vector3 dir = GetToPlayerXZ();
	if (dir.LengthSq() > 0.001f)
	{
		dir.Normalize();
		m_rotation.SetRotationYFromDirectionXZ(dir);
	}

}

void Enemy::Damage(int damage)
{
	if (IsDead())return;

	m_hp -= damage;

	// ダメージ数字を頭の上に出す(敵が消えても数字は残る)
	DamageText* text = NewGO<DamageText>(0, "damageText");
	text->Init(m_position + Vector3(0.0f, 100.0f, 0.0f), damage, IsDead());
	if (m_hp <= 0)
	{
		ScoreManager* score = FindGO<ScoreManager>("scoreManager");
		if (score != nullptr)
		{
			score->AddKillScore(m_killScore);

			score->AddBonusScore(m_addBonusScore);

		}

		m_isDying = true;
		m_modelRender.PlayAnimation(enAnimClip_Death, 0.05f);
		
	}
}



void Enemy::Render(RenderContext& rc)
{
	m_modelRender.Draw(rc);
}


