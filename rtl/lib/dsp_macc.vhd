-- Multiplieur-accumulateur sur un DSP48E1 instancie (pas d'inference, voir build.sh).
-- p <= a*b si first, sinon p + a*b. p est a jour 3 cycles apres valid, puis reste stable.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity dsp_macc is
  port (clk : in std_logic; valid, first : in std_logic;
        a : in signed(24 downto 0); b : in signed(17 downto 0); p : out signed(47 downto 0));
end entity;
architecture rtl of dsp_macc is
  component DSP48E1 is
    generic (ACASCREG, ADREG, ALUMODEREG, AREG, BCASCREG, BREG, CARRYINREG, CARRYINSELREG, CREG, DREG, INMODEREG, MREG, OPMODEREG, PREG : integer;
             A_INPUT, B_INPUT, USE_DPORT, USE_MULT, USE_PATTERN_DETECT, USE_SIMD, AUTORESET_PATDET, SEL_MASK, SEL_PATTERN : string);
    port (ACOUT : out std_logic_vector(29 downto 0); BCOUT : out std_logic_vector(17 downto 0);
          CARRYCASCOUT : out std_logic; CARRYOUT : out std_logic_vector(3 downto 0);
          MULTSIGNOUT, OVERFLOW, PATTERNBDETECT, PATTERNDETECT, UNDERFLOW : out std_logic;
          P, PCOUT : out std_logic_vector(47 downto 0);
          A, ACIN : in std_logic_vector(29 downto 0); ALUMODE : in std_logic_vector(3 downto 0);
          B, BCIN : in std_logic_vector(17 downto 0); C, PCIN : in std_logic_vector(47 downto 0);
          CARRYCASCIN, CARRYIN : in std_logic; CARRYINSEL : in std_logic_vector(2 downto 0);
          CEA1, CEA2, CEAD, CEALUMODE, CEB1, CEB2, CEC, CECARRYIN, CECTRL, CED, CEINMODE, CEM, CEP, CLK : in std_logic;
          D : in std_logic_vector(24 downto 0); INMODE : in std_logic_vector(4 downto 0);
          MULTSIGNIN : in std_logic; OPMODE : in std_logic_vector(6 downto 0);
          RSTA, RSTALLCARRYIN, RSTALUMODE, RSTB, RSTC, RSTCTRL, RSTD, RSTINMODE, RSTM, RSTP : in std_logic);
  end component;
  signal v1, v2, f1 : std_logic := '0';
  signal op : std_logic_vector(6 downto 0);
  signal pv : std_logic_vector(47 downto 0);
begin
  process (clk) begin if rising_edge(clk) then v1 <= valid; v2 <= v1; f1 <= first; end if; end process;
  op <= "0000101" when f1 = '1' else "0100101";      -- Z = 0 ou P ; X,Y = M
  p <= signed(pv);
  u : DSP48E1
    generic map (ACASCREG => 1, ADREG => 0, ALUMODEREG => 0, AREG => 1, BCASCREG => 1, BREG => 1, CARRYINREG => 0, CARRYINSELREG => 0,
                 CREG => 0, DREG => 0, INMODEREG => 0, MREG => 1, OPMODEREG => 1, PREG => 1,
                 A_INPUT => "DIRECT", B_INPUT => "DIRECT", USE_DPORT => "FALSE", USE_MULT => "MULTIPLY", USE_PATTERN_DETECT => "NO_PATDET",
                 USE_SIMD => "ONE48", AUTORESET_PATDET => "NO_RESET", SEL_MASK => "MASK", SEL_PATTERN => "PATTERN")
    port map (ACOUT => open, BCOUT => open, CARRYCASCOUT => open, CARRYOUT => open, MULTSIGNOUT => open, OVERFLOW => open,
              PATTERNBDETECT => open, PATTERNDETECT => open, UNDERFLOW => open, P => pv, PCOUT => open,
              A => std_logic_vector(resize(a, 30)), ACIN => (others => '0'), ALUMODE => "0000", B => std_logic_vector(b), BCIN => (others => '0'),
              C => (others => '0'), PCIN => (others => '0'), CARRYCASCIN => '0', CARRYIN => '0', CARRYINSEL => "000",
              CEA1 => '0', CEA2 => '1', CEAD => '0', CEALUMODE => '0', CEB1 => '0', CEB2 => '1', CEC => '0', CECARRYIN => '0', CECTRL => '1',
              CED => '0', CEINMODE => '0', CEM => '1', CEP => v2, CLK => clk, D => (others => '0'), INMODE => "00000", MULTSIGNIN => '0', OPMODE => op,
              RSTA => '0', RSTALLCARRYIN => '0', RSTALUMODE => '0', RSTB => '0', RSTC => '0', RSTCTRL => '0', RSTD => '0', RSTINMODE => '0', RSTM => '0', RSTP => '0');
end architecture;
