#include "stdafx.h"
#include "DamageText.h"




namespace
{
	const float LIFE_TIME = 0.8f;    // 表示される時間(秒)
	const float RISE_SPEED = 20.0f;  // 上に浮かぶ速さ(ワールド座標/秒)
	const float BASE_SCALE = 0.8f;    // 普段の文字の大きさ
}

bool DamageText::Start()
{
	wchar_t text[16];
	swprintf_s(text, L"%d", m_damage);
	m_font.SetText(text);
	m_font.SetPivot(0.5f, 0.5f);                                     // 数字の中心を基準にする
	//m_font.SetShadowParam(true, 2.0f, Vector4(0.0f, 0.0f, 0.0f, 1.0f)); // 黒い縁取りで読みやすく

	// 通常は白、とどめの一撃はオレンジ
	if (m_isKill) m_font.SetColor(1.0f, 0.55f, 0.1f, 1.0f);
	else          m_font.SetColor(1.0f, 1.0f, 1.0f, 1.0f);

	m_offsetX = (float)(rand() % 41 - 20);  // -20〜20px ずらす
	return true;
}

void DamageText::Update()
{
	float dt = g_gameTime->GetFrameDeltaTime();
	m_timer += dt;
	if (m_timer >= LIFE_TIME) {
		DeleteGO(this);
		return;
	}
	float t = m_timer / LIFE_TIME;   // 0 → 1

	// 上に浮かぶ
	Vector3 pos = m_worldPos;
	pos.y += RISE_SPEED * m_timer;

	// カメラの後ろにあるときは表示しない
	Vector3 toText = pos - g_camera3D->GetPosition();
	m_isVisible = toText.Dot(g_camera3D->GetForward()) > 0.0f;

	// 3D の位置 → 画面の位置
	Vector2 screen;
	g_camera3D->CalcScreenPositionFromWorldPosition(screen, pos);
	m_font.SetPosition(screen.x + m_offsetX, screen.y, 0.0f);

	// 出た瞬間だけ大きく → すぐ普段の大きさに戻る
	float pop = (t < 0.15f) ? 1.0f + (0.15f - t) / 0.15f * 0.6f : 1.0f;
	float killBoost = m_isKill ? 1.3f : 1.0f;
	m_font.SetScale(BASE_SCALE * pop * killBoost);

	// 後半でだんだん透明に
	Vector4 color = m_font.GetColor();
	color.w = (t < 0.5f) ? 1.0f : 1.0f - (t - 0.5f) / 0.5f;
	m_font.SetColor(color);
}

void DamageText::Render(RenderContext& rc)
{
	if (m_isVisible) {
		m_font.Draw(rc);
	}
}
